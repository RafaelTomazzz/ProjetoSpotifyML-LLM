import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator

from api.database import get_connection, initialize_database


load_dotenv()

PBKDF2_ITERATIONS = 600_000
TOKEN_LIFETIME_SECONDS = 3600
BASE_DIR = Path(__file__).resolve().parent.parent
SONGS_CSV_PATH = BASE_DIR / "datasets" / "songs.csv"
SONG_COLUMNS = ["id", "name", "album_name", "artists", "genre", "popularity"]
bearer_scheme = HTTPBearer(auto_error=False)


class APIModel(BaseModel):
    @field_validator("nome", "login", mode="before", check_fields=False)
    @classmethod
    def normalize_identity_fields(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class UsuarioCreate(APIModel):
    nome: str | None = Field(default=None, min_length=1)
    login: str = Field(min_length=1)
    senha: str = Field(min_length=1)
    musicas_curtidas: list[Any] | None = None
    generos_curtidas: list[Any] | None = None
    artistas_curtidos: list[Any] | None = None


class UsuarioUpdate(APIModel):
    nome: str | None = Field(default=None, min_length=1)
    login: str | None = Field(default=None, min_length=1)
    senha: str | None = Field(default=None, min_length=1)
    musicas_curtidas: list[Any] | None = None
    generos_curtidas: list[Any] | None = None
    artistas_curtidos: list[Any] | None = None


class UsuarioResponse(APIModel):
    id: int
    nome: str
    login: str
    musicas_curtidas: list[Any] | None
    generos_curtidas: list[Any] | None
    artistas_curtidos: list[Any] | None


class LoginRequest(APIModel):
    login: str = Field(min_length=1)
    senha: str = Field(min_length=1)


class LoginResponse(APIModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioResponse


class ChatCreate(APIModel):
    mensagens: list[Any] = Field(default_factory=list)
    data: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ChatUpdate(APIModel):
    mensagens: list[Any] | None = None
    data: datetime | None = None


class ChatResponse(APIModel):
    id: int
    mensagens: list[Any]
    data: datetime


class ChatQuestion(APIModel):
    id_usuario: int
    pergunta: str = Field(min_length=1)


class ChatQuestionUpdate(APIModel):
    pergunta: str = Field(min_length=1)


class FavoriteSongRequest(APIModel):
    id_usuario: int
    musica: Any


class FavoriteArtistRequest(APIModel):
    id_usuario: int
    artista: Any


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return "$".join(
        (
            "pbkdf2_sha256",
            str(PBKDF2_ITERATIONS),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(digest).decode("ascii"),
        )
    )


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected_digest = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            base64.b64decode(salt, validate=True),
            int(iterations),
        )
        return hmac.compare_digest(
            actual_digest,
            base64.b64decode(expected_digest, validate=True),
        )
    except (ValueError, TypeError):
        return False


def _token_secret() -> bytes:
    secret = os.getenv("MUSICAI_TOKEN_SECRET")
    if not secret or len(secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "MUSICAI_TOKEN_SECRET precisa ter ao menos "
                "32 bytes e estar configurada."
            ),
        )
    return secret.encode("utf-8")


def _base64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _create_access_token(user_id: int) -> str:
    now = int(datetime.now(timezone.utc).timestamp())
    header = _base64url_encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
    )
    payload = _base64url_encode(
        json.dumps(
            {"sub": user_id, "iat": now, "exp": now + TOKEN_LIFETIME_SECONDS},
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = hmac.new(_token_secret(), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_base64url_encode(signature)}"


def _decode_access_token(token: str) -> dict[str, Any]:
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        expected_signature = hmac.new(
            _token_secret(), signing_input, hashlib.sha256
        ).digest()
        signature = base64.urlsafe_b64decode(
            signature_part + "=" * (-len(signature_part) % 4)
        )
        if not hmac.compare_digest(signature, expected_signature):
            raise ValueError("Invalid token signature")

        header = json.loads(
            base64.urlsafe_b64decode(
                header_part + "=" * (-len(header_part) % 4)
            )
        )
        payload = json.loads(
            base64.urlsafe_b64decode(
                payload_part + "=" * (-len(payload_part) % 4)
            )
        )
        if (
            not isinstance(header, dict)
            or header.get("alg") != "HS256"
            or header.get("typ") != "JWT"
            or not isinstance(payload, dict)
            or not isinstance(payload.get("sub"), int)
            or not isinstance(payload.get("exp"), int)
            or payload["exp"] <= int(datetime.now(timezone.utc).timestamp())
        ):
            raise ValueError("Invalid token claims")
        return payload
    except HTTPException:
        raise
    except (
        ValueError,
        TypeError,
        KeyError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        binascii.Error,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def authenticated_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> int:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = _decode_access_token(credentials.credentials)
    user_id = payload["sub"]
    with get_connection() as connection:
        user = connection.execute(
            "SELECT id FROM USUARIOS WHERE id = ?", (user_id,)
        ).fetchone()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário do token não existe.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id


def _ensure_user_access(path_user_id: int, authenticated_id: int) -> None:
    if path_user_id != authenticated_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="O token não pertence a este usuário.",
        )


def _usuario_from_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "login": row["login"],
        "musicas_curtidas": (
            json.loads(row["musicas_curtidas"])
            if row["musicas_curtidas"] is not None
            else None
        ),
        "generos_curtidas": (
            json.loads(row["generos_curtidas"])
            if row["generos_curtidas"] is not None
            else None
        ),
        "artistas_curtidos": (
            json.loads(row["artistas_curtidos"])
            if row["artistas_curtidos"] is not None
            else None
        ),
    }


def _chat_from_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "mensagens": json.loads(row["mensagens"]),
        "data": row["data"],
    }


def _require_user(connection: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    row = connection.execute(
        "SELECT id FROM USUARIOS WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return row


def _get_user_chat(
    connection: sqlite3.Connection, user_id: int, chat_id: int
) -> sqlite3.Row:
    row = connection.execute(
        """
        SELECT CHATS.id, CHATS.mensagens, CHATS.data
        FROM CHATS
        JOIN USUARIOS_CHAT ON USUARIOS_CHAT.id_chat = CHATS.id
        WHERE USUARIOS_CHAT.id_usuario = ? AND CHATS.id = ?
        """,
        (user_id, chat_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Chat não encontrado.")
    return row


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="MusicAI API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "MUSICAI_CORS_ORIGINS",
            "http://localhost:8081,http://127.0.0.1:8081,"
            "http://localhost:19006,http://localhost:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/create-usuario",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
)
@app.post(
    "/usuarios",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_usuario(usuario: UsuarioCreate) -> dict[str, Any]:
    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO USUARIOS
                    (
                        nome, login, senha, musicas_curtidas,
                        generos_curtidas, artistas_curtidos
                    )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario.nome or usuario.login,
                    usuario.login,
                    _hash_password(usuario.senha),
                    (
                        json.dumps(usuario.musicas_curtidas, ensure_ascii=False)
                        if usuario.musicas_curtidas is not None
                        else None
                    ),
                    (
                        json.dumps(usuario.generos_curtidas, ensure_ascii=False)
                        if usuario.generos_curtidas is not None
                        else None
                    ),
                    (
                        json.dumps(usuario.artistas_curtidos, ensure_ascii=False)
                        if usuario.artistas_curtidos is not None
                        else None
                    ),
                ),
            )
            row = connection.execute(
                "SELECT * FROM USUARIOS WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
    except sqlite3.IntegrityError as error:
        if "USUARIOS.login" in str(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este login já está cadastrado.",
            ) from error
        raise
    return _usuario_from_row(row)


@app.get("/usuarios/{user_id}", response_model=UsuarioResponse)
def obter_usuario(
    user_id: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM USUARIOS WHERE id = ?", (user_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return _usuario_from_row(row)


@app.patch("/usuarios/{user_id}", response_model=UsuarioResponse)
def atualizar_usuario(
    user_id: int,
    atualizacao: UsuarioUpdate,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(user_id, authenticated_id)
    valores = atualizacao.model_dump(exclude_unset=True)
    if not valores:
        raise HTTPException(status_code=422, detail="Informe ao menos um campo.")
    if any(
        valores.get(campo) is None
        for campo in ("nome", "login", "senha")
        if campo in valores
    ):
        raise HTTPException(
            status_code=422,
            detail="Nome, login e senha não podem ser nulos.",
        )

    if "senha" in valores:
        valores["senha"] = _hash_password(valores["senha"])
    for campo in (
        "musicas_curtidas",
        "generos_curtidas",
        "artistas_curtidos",
    ):
        if campo in valores and valores[campo] is not None:
            valores[campo] = json.dumps(valores[campo], ensure_ascii=False)

    try:
        with get_connection() as connection:
            _require_user(connection, user_id)
            assignments = ", ".join(f"{campo} = ?" for campo in valores)
            connection.execute(
                f"UPDATE USUARIOS SET {assignments} WHERE id = ?",
                (*valores.values(), user_id),
            )
            row = connection.execute(
                "SELECT * FROM USUARIOS WHERE id = ?", (user_id,)
            ).fetchone()
    except sqlite3.IntegrityError as error:
        if "USUARIOS.login" in str(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este login já está cadastrado.",
            ) from error
        raise
    return _usuario_from_row(row)


@app.delete("/usuarios/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_usuario(
    user_id: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> Response:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        _require_user(connection, user_id)
        connection.execute("DELETE FROM USUARIOS WHERE id = ?", (user_id,))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/login-usuario", response_model=LoginResponse)
@app.post("/auth/login", response_model=LoginResponse)
def autenticar(credenciais: LoginRequest) -> dict[str, Any]:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM USUARIOS WHERE login = ?", (credenciais.login,)
        ).fetchone()
    if row is None or not _verify_password(credenciais.senha, row["senha"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login ou senha inválidos.",
        )
    return {
        "access_token": _create_access_token(row["id"]),
        "token_type": "bearer",
        "usuario": _usuario_from_row(row),
    }


@app.get("/usuarios/{user_id}/chats", response_model=list[ChatResponse])
def listar_chats(
    user_id: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> list[dict[str, Any]]:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        _require_user(connection, user_id)
        rows = connection.execute(
            """
            SELECT CHATS.id, CHATS.mensagens, CHATS.data
            FROM CHATS
            JOIN USUARIOS_CHAT ON USUARIOS_CHAT.id_chat = CHATS.id
            WHERE USUARIOS_CHAT.id_usuario = ?
            ORDER BY CHATS.data DESC, CHATS.id DESC
            """,
            (user_id,),
        ).fetchall()
    return [_chat_from_row(row) for row in rows]


@app.post(
    "/usuarios/{user_id}/chats",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_chat(
    user_id: int,
    chat: ChatCreate,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        _require_user(connection, user_id)
        cursor = connection.execute(
            "INSERT INTO CHATS (mensagens, data) VALUES (?, ?)",
            (
                json.dumps(chat.mensagens, ensure_ascii=False),
                chat.data.isoformat(),
            ),
        )
        chat_id = cursor.lastrowid
        connection.execute(
            "INSERT INTO USUARIOS_CHAT (id_usuario, id_chat) VALUES (?, ?)",
            (user_id, chat_id),
        )
        row = connection.execute(
            "SELECT * FROM CHATS WHERE id = ?", (chat_id,)
        ).fetchone()
    return _chat_from_row(row)


@app.get(
    "/usuarios/{user_id}/chats/{chat_id}",
    response_model=ChatResponse,
)
def obter_chat(
    user_id: int,
    chat_id: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        row = _get_user_chat(connection, user_id, chat_id)
    return _chat_from_row(row)


@app.patch(
    "/usuarios/{user_id}/chats/{chat_id}",
    response_model=ChatResponse,
)
def atualizar_chat(
    user_id: int,
    chat_id: int,
    atualizacao: ChatUpdate,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(user_id, authenticated_id)
    valores = atualizacao.model_dump(exclude_unset=True)
    if not valores:
        raise HTTPException(status_code=422, detail="Informe ao menos um campo.")
    if "mensagens" in valores:
        if valores["mensagens"] is None:
            raise HTTPException(
                status_code=422, detail="Mensagens não podem ser nulas."
            )
        valores["mensagens"] = json.dumps(
            valores["mensagens"], ensure_ascii=False
        )
    if "data" in valores:
        if valores["data"] is None:
            raise HTTPException(status_code=422, detail="Data não pode ser nula.")
        valores["data"] = valores["data"].isoformat()

    with get_connection() as connection:
        _get_user_chat(connection, user_id, chat_id)
        assignments = ", ".join(f"{campo} = ?" for campo in valores)
        connection.execute(
            f"UPDATE CHATS SET {assignments} WHERE id = ?",
            (*valores.values(), chat_id),
        )
        row = connection.execute(
            "SELECT * FROM CHATS WHERE id = ?", (chat_id,)
        ).fetchone()
    return _chat_from_row(row)


@app.delete(
    "/usuarios/{user_id}/chats/{chat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def excluir_chat(
    user_id: int,
    chat_id: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> Response:
    _ensure_user_access(user_id, authenticated_id)
    with get_connection() as connection:
        _get_user_chat(connection, user_id, chat_id)
        connection.execute("DELETE FROM CHATS WHERE id = ?", (chat_id,))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _validate_chat_history(messages: Any) -> list[dict[str, Any]]:
    allowed_roles = {"assistant", "tool", "user"}
    if not isinstance(messages, list) or any(
        not isinstance(message, dict)
        or message.get("role") not in allowed_roles
        for message in messages
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O histórico do chat contém mensagens inválidas.",
        )
    return messages


def _perfil_do_usuario(user_id: int) -> Any:
    """Perfil content-based a partir dos favoritos; None se não houver."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM USUARIOS WHERE id = ?", (user_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    usuario = _usuario_from_row(row)
    if not any(
        usuario[c]
        for c in ("musicas_curtidas", "generos_curtidas", "artistas_curtidos")
    ):
        return None
    try:
        from model.recomendador import perfil_do_usuario

        return perfil_do_usuario(
            usuario["musicas_curtidas"],
            usuario["generos_curtidas"],
            usuario["artistas_curtidos"],
        )
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error


def _responder_llm(
    history: list[dict[str, Any]], question: str, user_id: int | None = None
) -> tuple[str, list[dict[str, Any]]]:
    if not os.getenv("NVIDIA_API_KEY"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="NVIDIA_API_KEY não está configurada.",
        )

    from model.chat import Chat

    # O chat responde só ao pedido do usuário: o perfil (gêneros/músicas
    # curtidas) não entra na recomendação, para não distorcer pedidos como
    # "músicas parecidas com X". O perfil continua valendo em /recomendacoes.
    chat = Chat(perfil=None)
    chat.messages = [chat.messages[0], *history]
    answer = chat.responder(question)
    return answer, chat.messages[1:]


@app.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_chat_com_llm(
    request: ChatQuestion,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(request.id_usuario, authenticated_id)
    with get_connection() as connection:
        _require_user(connection, request.id_usuario)

    answer, messages = _responder_llm([], request.pergunta, request.id_usuario)
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO CHATS (mensagens, data) VALUES (?, ?)",
            (json.dumps(messages, ensure_ascii=False), now),
        )
        chat_id = cursor.lastrowid
        connection.execute(
            "INSERT INTO USUARIOS_CHAT (id_usuario, id_chat) VALUES (?, ?)",
            (request.id_usuario, chat_id),
        )
    return {"id": chat_id, "mensagens": messages, "data": now}


@app.put(
    "/chat/{id_usuario}/{id_chat}",
    response_model=ChatResponse,
)
def enviar_mensagem_chat(
    id_usuario: int,
    id_chat: int,
    request: ChatQuestionUpdate,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(id_usuario, authenticated_id)
    with get_connection() as connection:
        row = _get_user_chat(connection, id_usuario, id_chat)
    history = _validate_chat_history(json.loads(row["mensagens"]))
    _, messages = _responder_llm(history, request.pergunta, id_usuario)
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as connection:
        _get_user_chat(connection, id_usuario, id_chat)
        connection.execute(
            "UPDATE CHATS SET mensagens = ?, data = ? WHERE id = ?",
            (json.dumps(messages, ensure_ascii=False), now, id_chat),
        )
    return {"id": id_chat, "mensagens": messages, "data": now}


@app.get(
    "/chats/{id_usuario}/{id_chat}",
    response_model=ChatResponse,
)
def obter_chat_por_usuario(
    id_usuario: int,
    id_chat: int,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(id_usuario, authenticated_id)
    with get_connection() as connection:
        row = _get_user_chat(connection, id_usuario, id_chat)
    return _chat_from_row(row)


def _add_favorite(
    user_id: int,
    column: Literal["musicas_curtidas", "artistas_curtidos"],
    item: Any,
) -> dict[str, Any]:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM USUARIOS WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        favorites = json.loads(row[column]) if row[column] is not None else []
        if item not in favorites:
            favorites.append(item)
            update_queries = {
                "musicas_curtidas": (
                    "UPDATE USUARIOS SET musicas_curtidas = ? WHERE id = ?"
                ),
                "artistas_curtidos": (
                    "UPDATE USUARIOS SET artistas_curtidos = ? WHERE id = ?"
                ),
            }
            connection.execute(
                update_queries[column],
                (json.dumps(favorites, ensure_ascii=False), user_id),
            )
        updated_row = connection.execute(
            "SELECT * FROM USUARIOS WHERE id = ?", (user_id,)
        ).fetchone()
    return _usuario_from_row(updated_row)


@app.put("/add-musica-curtida", response_model=UsuarioResponse)
def adicionar_musica_curtida(
    request: FavoriteSongRequest,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(request.id_usuario, authenticated_id)
    return _add_favorite(request.id_usuario, "musicas_curtidas", request.musica)


@app.put("/add-artista-curtido", response_model=UsuarioResponse)
def adicionar_artista_curtido(
    request: FavoriteArtistRequest,
    authenticated_id: int = Depends(authenticated_user_id),
) -> dict[str, Any]:
    _ensure_user_access(request.id_usuario, authenticated_id)
    return _add_favorite(request.id_usuario, "artistas_curtidos", request.artista)


def _catalogo_ou_503():
    try:
        from model.recomendador import carregar_catalogo

        return carregar_catalogo()
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error


def _registros(frame: Any) -> list[dict[str, Any]]:
    return json.loads(frame.astype(object).to_json(orient="records"))


@app.get("/catalogo/generos")
def listar_generos(
    limite: int = Query(default=40, ge=1, le=200),
    principais: bool = False,
) -> list[dict[str, Any]]:
    """Gêneros mais frequentes do catálogo (sem os regionais).

    Com principais=true, só gêneros amplos (rock, pop, hip-hop...).
    """
    return _catalogo_ou_503().generos_populares(limite, principais)


@app.get("/catalogo/populares")
def listar_populares(
    limite: int = Query(default=24, ge=1, le=100),
    genero: str | None = None,
) -> list[dict[str, Any]]:
    """Faixas mais populares, opcionalmente de um gênero, 1 por artista."""
    return _registros(_catalogo_ou_503().populares(limite, genero))


@app.get("/catalogo/busca")
def buscar_musicas(
    q: str = Query(min_length=2),
    limite: int = Query(default=20, ge=1, le=50),
) -> list[dict[str, Any]]:
    """Busca por nome da música ou do artista."""
    return _registros(_catalogo_ou_503().buscar(q, limite))


@app.get("/usuarios/{user_id}/recomendacoes")
def recomendar_para_usuario(
    user_id: int,
    quantidade: int = Query(default=10, ge=1, le=50),
    authenticated_id: int = Depends(authenticated_user_id),
) -> list[dict[str, Any]]:
    """Recomendações personalizadas (content-based) a partir dos favoritos.

    Sem favoritos, retorna as faixas mais populares.
    """
    _ensure_user_access(user_id, authenticated_id)
    perfil = _perfil_do_usuario(user_id)
    try:
        from model.recomendador import recomendar_para_perfil
        from model.recomendador import recomendar, carregar_catalogo

        if perfil is None:
            frame = recomendar(carregar_catalogo(), quantidade=quantidade)
        else:
            frame = recomendar_para_perfil(perfil, quantidade)
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error
    frame = frame.drop(columns=["distancia"]).astype(object)
    return json.loads(frame.to_json(orient="records"))


def _song_records(frame: Any) -> list[dict[str, Any]]:
    import pandas as pd

    songs = []
    for row in frame[SONG_COLUMNS].to_dict("records"):
        song: dict[str, Any] = {}
        for column in SONG_COLUMNS:
            value = row[column]
            if column == "artists":
                song[column] = json.loads(value) if isinstance(value, str) else []
            elif pd.isna(value):
                song[column] = None
            elif column == "popularity":
                song[column] = float(value)
            else:
                song[column] = str(value)
        songs.append(song)
    return songs


@lru_cache(maxsize=1)
def _load_popular_songs() -> tuple[
    list[dict[str, Any]], dict[str, list[dict[str, Any]]]
]:
    import pandas as pd

    global_top = None
    genre_tops: dict[str, Any] = {}
    for chunk in pd.read_csv(
        SONGS_CSV_PATH,
        usecols=SONG_COLUMNS,
        chunksize=50_000,
        dtype={"id": "string", "artists": "string", "genre": "string"},
    ):
        chunk["popularity"] = pd.to_numeric(
            chunk["popularity"], errors="coerce"
        )
        chunk = chunk.dropna(subset=["popularity"])
        if chunk.empty:
            continue

        chunk["_genre_key"] = (
            chunk["genre"].astype("string").fillna("").str.strip().str.casefold()
        )
        chunk_top = chunk.sort_values(
            ["popularity", "id"],
            ascending=[False, True],
            kind="mergesort",
        ).head(20)
        if global_top is not None:
            chunk_top = pd.concat([global_top, chunk_top], ignore_index=True)
            chunk_top = chunk_top.sort_values(
                ["popularity", "id"],
                ascending=[False, True],
                kind="mergesort",
            ).head(20)
        global_top = chunk_top

        for genre, group in chunk.groupby("_genre_key", sort=False):
            genre_top = group.sort_values(
                ["popularity", "id"],
                ascending=[False, True],
                kind="mergesort",
            ).head(20)
            if genre in genre_tops:
                genre_top = pd.concat(
                    [genre_tops[genre], genre_top],
                    ignore_index=True,
                )
                genre_top = genre_top.sort_values(
                    ["popularity", "id"],
                    ascending=[False, True],
                    kind="mergesort",
                ).head(20)
            genre_tops[genre] = genre_top

    return (
        _song_records(global_top) if global_top is not None else [],
        {genre: _song_records(frame) for genre, frame in genre_tops.items()},
    )


@app.get("/musicas")
def listar_musicas_populares() -> list[dict[str, Any]]:
    popular_songs, _ = _load_popular_songs()
    return popular_songs


@app.get("/musicas-by-genero/{genero}")
def listar_musicas_populares_por_genero(
    genero: str,
) -> list[dict[str, Any]]:
    genero_key = genero.strip().casefold()
    if not genero_key:
        raise HTTPException(status_code=422, detail="Gênero não pode ser vazio.")
    _, songs_by_genre = _load_popular_songs()
    if genero_key not in songs_by_genre:
        raise HTTPException(
            status_code=404,
            detail=f"Nenhuma música encontrada para o gênero {genero!r}.",
        )
    return songs_by_genre[genero_key]

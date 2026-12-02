import csv
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from api.database import get_connection, initialize_database
from api.main import (
    ChatCreate,
    ChatQuestion,
    ChatQuestionUpdate,
    ChatUpdate,
    FavoriteArtistRequest,
    FavoriteSongRequest,
    LoginRequest,
    UsuarioCreate,
    UsuarioUpdate,
    _load_popular_songs,
    adicionar_artista_curtido,
    adicionar_musica_curtida,
    authenticated_user_id,
    autenticar,
    atualizar_chat,
    atualizar_usuario,
    criar_chat,
    criar_chat_com_llm,
    criar_usuario,
    enviar_mensagem_chat,
    listar_musicas_populares,
    listar_musicas_populares_por_genero,
    listar_chats,
    obter_chat,
    obter_chat_por_usuario,
)


class APITestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_database_path = os.environ.get("MUSICAI_DATABASE_PATH")
        self.previous_token_secret = os.environ.get("MUSICAI_TOKEN_SECRET")
        os.environ["MUSICAI_DATABASE_PATH"] = str(
            Path(self.temp_dir.name) / "test.db"
        )
        os.environ["MUSICAI_TOKEN_SECRET"] = (
            "test-only-signing-secret-at-least-32-bytes"
        )
        initialize_database()

    def tearDown(self) -> None:
        _load_popular_songs.cache_clear()
        if self.previous_database_path is None:
            os.environ.pop("MUSICAI_DATABASE_PATH", None)
        else:
            os.environ["MUSICAI_DATABASE_PATH"] = self.previous_database_path
        if self.previous_token_secret is None:
            os.environ.pop("MUSICAI_TOKEN_SECRET", None)
        else:
            os.environ["MUSICAI_TOKEN_SECRET"] = self.previous_token_secret
        self.temp_dir.cleanup()

    def test_database_contains_the_requested_tables_and_columns(self) -> None:
        expected_columns = {
            "USUARIOS": [
                "id",
                "nome",
                "login",
                "senha",
                "musicas_curtidas",
                "generos_curtidas",
                "artistas_curtidos",
            ],
            "USUARIOS_CHAT": ["id_usuario", "id_chat"],
            "CHATS": ["id", "mensagens", "data"],
        }

        with get_connection() as connection:
            for table, columns in expected_columns.items():
                actual_columns = [
                    row["name"]
                    for row in connection.execute(
                        f"PRAGMA table_info({table})"
                    ).fetchall()
                ]
                self.assertEqual(actual_columns, columns)

    def test_database_migrates_existing_users_table_for_artist_favorites(self) -> None:
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
        try:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE USUARIOS (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nome TEXT NOT NULL,
                        login TEXT NOT NULL UNIQUE,
                        senha TEXT NOT NULL,
                        musicas_curtidas TEXT,
                        generos_curtidas TEXT
                    )
                    """
                )
        finally:
            connection.close()

        with patch.dict(
            os.environ, {"MUSICAI_DATABASE_PATH": str(legacy_path)}
        ):
            initialize_database()
            with get_connection() as connection:
                columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(USUARIOS)"
                    ).fetchall()
                }

        self.assertIn("artistas_curtidos", columns)

    def test_user_password_is_hashed_and_favorites_round_trip(self) -> None:
        usuario = criar_usuario(
            UsuarioCreate(
                nome="Ana",
                login="ana",
                senha=" senha-segura ",
                musicas_curtidas=["spotify:track:123"],
                generos_curtidas=["indie rock"],
            )
        )

        self.assertEqual(usuario["musicas_curtidas"], ["spotify:track:123"])
        self.assertEqual(usuario["generos_curtidas"], ["indie rock"])
        with get_connection() as connection:
            stored_password = connection.execute(
                "SELECT senha FROM USUARIOS WHERE id = ?", (usuario["id"],)
            ).fetchone()["senha"]
        self.assertNotEqual(stored_password, "senha-segura")
        self.assertTrue(stored_password.startswith("pbkdf2_sha256$"))
        self.assertEqual(
            autenticar(
                LoginRequest(login="ana", senha=" senha-segura ")
            )["usuario"]["id"],
            usuario["id"],
        )
        with self.assertRaises(HTTPException):
            autenticar(LoginRequest(login="ana", senha="senha-segura"))

    def test_duplicate_login_and_invalid_password_are_rejected(self) -> None:
        criar_usuario(UsuarioCreate(nome="Ana", login="ana", senha="senha"))

        with self.assertRaises(HTTPException) as duplicate_error:
            criar_usuario(UsuarioCreate(nome="Outra", login="ana", senha="senha"))
        self.assertEqual(duplicate_error.exception.status_code, 409)

        with self.assertRaises(HTTPException) as login_error:
            autenticar(LoginRequest(login="ana", senha="incorreta"))
        self.assertEqual(login_error.exception.status_code, 401)

    def test_chats_are_linked_and_updates_are_scoped_to_the_user(self) -> None:
        usuario = criar_usuario(UsuarioCreate(nome="Ana", login="ana", senha="senha"))
        outro_usuario = criar_usuario(
            UsuarioCreate(nome="Bia", login="bia", senha="senha")
        )
        chat = criar_chat(
            usuario["id"],
            ChatCreate(mensagens=[{"role": "user", "content": "Olá"}]),
            usuario["id"],
        )

        self.assertEqual(
            listar_chats(usuario["id"], usuario["id"])[0]["id"],
            chat["id"],
        )
        atualizado = atualizar_chat(
            usuario["id"],
            chat["id"],
            ChatUpdate(mensagens=[{"role": "assistant", "content": "Oi"}]),
            usuario["id"],
        )
        self.assertEqual(
            atualizado["mensagens"],
            [{"role": "assistant", "content": "Oi"}],
        )
        with self.assertRaises(HTTPException) as access_error:
            obter_chat(outro_usuario["id"], chat["id"], outro_usuario["id"])
        self.assertEqual(access_error.exception.status_code, 404)

    def test_user_update_clears_nullable_favorites(self) -> None:
        usuario = criar_usuario(
            UsuarioCreate(
                nome="Ana",
                login="ana",
                senha="senha",
                musicas_curtidas=["spotify:track:123"],
            )
        )

        atualizado = atualizar_usuario(
            usuario["id"],
            UsuarioUpdate(musicas_curtidas=None),
            usuario["id"],
        )

        self.assertIsNone(atualizado["musicas_curtidas"])

    def test_login_returns_a_signed_token_and_public_user_data(self) -> None:
        usuario = criar_usuario(UsuarioCreate(login="ana", senha="senha"))

        resultado = autenticar(LoginRequest(login="ana", senha="senha"))
        credenciais = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=resultado["access_token"],
        )

        self.assertEqual(authenticated_user_id(credenciais), usuario["id"])
        self.assertNotIn("senha", resultado["usuario"])
        self.assertIsNone(resultado["usuario"]["musicas_curtidas"])
        self.assertIsNone(resultado["usuario"]["generos_curtidas"])
        self.assertIsNone(resultado["usuario"]["artistas_curtidos"])

    def test_favorite_routes_append_items_without_duplicates(self) -> None:
        usuario = criar_usuario(UsuarioCreate(login="ana", senha="senha"))

        adicionar_musica_curtida(
            FavoriteSongRequest(id_usuario=usuario["id"], musica="track-1"),
            usuario["id"],
        )
        resultado = adicionar_musica_curtida(
            FavoriteSongRequest(id_usuario=usuario["id"], musica="track-1"),
            usuario["id"],
        )
        artista = adicionar_artista_curtido(
            FavoriteArtistRequest(id_usuario=usuario["id"], artista="Artista"),
            usuario["id"],
        )

        self.assertEqual(resultado["musicas_curtidas"], ["track-1"])
        self.assertEqual(artista["artistas_curtidos"], ["Artista"])

    @patch("api.main._responder_llm")
    def test_llm_chat_creation_update_and_read(self, responder_llm) -> None:
        usuario = criar_usuario(UsuarioCreate(login="ana", senha="senha"))
        history_after_create = [
            {"role": "user", "content": "Quero rock"},
            {"role": "assistant", "content": "Experimente esta seleção."},
        ]
        history_after_update = [
            *history_after_create,
            {"role": "user", "content": "Mais animado"},
            {"role": "assistant", "content": "Aqui estão opções animadas."},
        ]
        responder_llm.side_effect = [
            ("Experimente esta seleção.", history_after_create),
            ("Aqui estão opções animadas.", history_after_update),
        ]

        chat = criar_chat_com_llm(
            ChatQuestion(id_usuario=usuario["id"], pergunta="Quero rock"),
            usuario["id"],
        )
        atualizado = enviar_mensagem_chat(
            usuario["id"],
            chat["id"],
            ChatQuestionUpdate(pergunta="Mais animado"),
            usuario["id"],
        )
        consultado = obter_chat_por_usuario(
            usuario["id"], chat["id"], usuario["id"]
        )

        self.assertEqual(len(responder_llm.call_args_list), 2)
        self.assertEqual(atualizado["mensagens"], history_after_update)
        self.assertEqual(consultado["mensagens"], history_after_update)

    def test_music_routes_return_top_twenty_and_filter_genre(self) -> None:
        csv_path = Path(self.temp_dir.name) / "songs.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=[
                "id",
                "name",
                "album_name",
                "artists",
                "genre",
                "popularity",
            ])
            writer.writeheader()
            for index in range(23):
                writer.writerow({
                    "id": f"rock-{index:02}",
                    "name": f"Rock {index}",
                    "album_name": "Album",
                    "artists": json.dumps(["Artista"]),
                    "genre": "Rock",
                    "popularity": index,
                })
            writer.writerow({
                "id": "pop-01",
                "name": "Pop",
                "album_name": "Album",
                "artists": json.dumps(["Artista Pop"]),
                "genre": "Pop",
                "popularity": 100,
            })

        with patch("api.main.SONGS_CSV_PATH", csv_path):
            _load_popular_songs.cache_clear()
            top_songs = listar_musicas_populares()
            rock_songs = listar_musicas_populares_por_genero("rOcK")

        self.assertEqual(len(top_songs), 20)
        self.assertEqual(top_songs[0]["id"], "pop-01")
        self.assertEqual(len(rock_songs), 20)
        self.assertEqual(rock_songs[0]["id"], "rock-22")
        self.assertEqual(rock_songs[0]["artists"], ["Artista"])


if __name__ == "__main__":
    unittest.main()

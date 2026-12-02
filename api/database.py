import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator


BASE_DIR = Path(__file__).resolve().parent.parent


def _database_path() -> Path:
    return Path(
        os.getenv("MUSICAI_DATABASE_PATH", str(BASE_DIR / "data" / "musicai.db"))
    )


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS USUARIOS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE,
                senha TEXT NOT NULL,
                musicas_curtidas TEXT,
                generos_curtidas TEXT,
                artistas_curtidos TEXT
            );

            CREATE TABLE IF NOT EXISTS CHATS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mensagens TEXT NOT NULL,
                data TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS USUARIOS_CHAT (
                id_usuario INTEGER NOT NULL
                    REFERENCES USUARIOS(id) ON DELETE CASCADE,
                id_chat INTEGER NOT NULL
                    REFERENCES CHATS(id) ON DELETE CASCADE,
                PRIMARY KEY (id_usuario, id_chat)
            );

            CREATE INDEX IF NOT EXISTS idx_usuarios_chat_id_chat
                ON USUARIOS_CHAT(id_chat);
            """
        )
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(USUARIOS)").fetchall()
        }
        if "artistas_curtidos" not in columns:
            connection.execute(
                "ALTER TABLE USUARIOS ADD COLUMN artistas_curtidos TEXT"
            )

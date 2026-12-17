from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Iterator

import bcrypt


PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "users.db"


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def create_users_table() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password BLOB NOT NULL,
                role TEXT NOT NULL DEFAULT 'User',
                status TEXT NOT NULL DEFAULT 'Active',
                created_at TEXT,
                last_login TEXT
            )
            """
        )

        existing_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        migrations = {
            "role": "TEXT NOT NULL DEFAULT 'User'",
            "status": "TEXT NOT NULL DEFAULT 'Active'",
            "created_at": "TEXT",
            "last_login": "TEXT",
        }
        for column, definition in migrations.items():
            if column not in existing_columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")

        conn.execute(
            "UPDATE users SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"
        )
        conn.execute(
            "UPDATE users SET role = 'User' WHERE role IS NULL OR role = ''"
        )
        conn.execute(
            "UPDATE users SET status = 'Active' WHERE status IS NULL OR status = ''"
        )

        admin_exists = conn.execute(
            "SELECT 1 FROM users WHERE role = 'Admin' LIMIT 1"
        ).fetchone()
        if not admin_exists:
            first_user = conn.execute(
                "SELECT id FROM users ORDER BY id LIMIT 1"
            ).fetchone()
            if first_user:
                conn.execute(
                    "UPDATE users SET role = 'Admin' WHERE id = ?",
                    (first_user[0],),
                )


def register_user(name: str, email: str, password: str) -> tuple[bool, str]:
    if not name.strip() or not email.strip() or not password:
        return False, "Please fill in all fields."
    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    normalized_email = email.strip().lower()
    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    try:
        with _connection() as conn:
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            role = "Admin" if user_count == 0 else "User"
            conn.execute(
                """
                INSERT INTO users (name, email, password, role, status, created_at)
                VALUES (?, ?, ?, ?, 'Active', CURRENT_TIMESTAMP)
                """,
                (name.strip(), normalized_email, hashed_password, role),
            )
        return True, "Registration successful!"
    except sqlite3.IntegrityError:
        return False, "This email is already registered."


def login_user(email: str, password: str) -> dict[str, object] | None:
    normalized_email = email.strip().lower()
    with _connection() as conn:
        user = conn.execute(
            """
            SELECT id, name, email, password, role, status
            FROM users
            WHERE email = ?
            """,
            (normalized_email,),
        ).fetchone()

        if not user or user[5] != "Active":
            return None
        if not bcrypt.checkpw(password.encode("utf-8"), user[3]):
            return None

        conn.execute(
            "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
            (user[0],),
        )

    return {
        "id": user[0],
        "name": user[1],
        "email": user[2],
        "role": user[4],
        "status": user[5],
    }


def get_user_profile(user_id: int) -> dict[str, object] | None:
    with _connection() as conn:
        user = conn.execute(
            """
            SELECT id, name, email, role, status, created_at, last_login
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

    if not user:
        return None
    return {
        "id": user[0],
        "name": user[1],
        "email": user[2],
        "role": user[3],
        "status": user[4],
        "created_at": user[5],
        "last_login": user[6],
    }


def get_user_directory() -> list[dict[str, object]]:
    with _connection() as conn:
        rows = conn.execute(
            """
            SELECT id, name, email, role, status, created_at, last_login
            FROM users
            ORDER BY id
            """
        ).fetchall()

    return [
        {
            "id": row[0],
            "name": row[1],
            "email": row[2],
            "role": row[3],
            "status": row[4],
            "created_at": row[5],
            "last_login": row[6],
        }
        for row in rows
    ]

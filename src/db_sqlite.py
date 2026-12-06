# src/db_sqlite.py
"""
Fonctions d'accès à la base SQLite pour l'application agritech.
Version Synology — remplace db.py (PostgreSQL) pour Synology DS118.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from werkzeug.security import generate_password_hash, check_password_hash

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

DB_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DB_DIR / "cropshield.db"


def get_connection():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    email           TEXT NOT NULL UNIQUE,
                    password_hash   TEXT NOT NULL,
                    name            TEXT NOT NULL,
                    role            TEXT DEFAULT 'user',
                    avatar          TEXT,
                    language        TEXT DEFAULT 'fr',
                    created_at      TEXT NOT NULL
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS consultations (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id           INTEGER,
                    crop              TEXT NOT NULL,
                    environment       TEXT NOT NULL,
                    location          TEXT,
                    image_path        TEXT,
                    user_notes        TEXT NOT NULL,
                    image_description TEXT,
                    question          TEXT NOT NULL,
                    answer            TEXT NOT NULL,
                    model_name        TEXT NOT NULL,
                    pdf_path          TEXT,
                    language          TEXT DEFAULT 'fr',
                    created_at        TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                );
            """)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# OUTILS MOTS DE PASSE
# ---------------------------------------------------------------------------

def hash_password(password_plain: str) -> str:
    return generate_password_hash(password_plain)


def verify_password(password_hash: str, password_plain: str) -> bool:
    return check_password_hash(password_hash, password_plain)


# ---------------------------------------------------------------------------
# UTILISATEURS
# ---------------------------------------------------------------------------

def get_user_by_email(email: str):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, email, name, role, password_hash, avatar, language FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def login(email: str, password_plain: str):
    user = get_user_by_email(email)
    if user is None:
        return None
    if not verify_password(user["password_hash"], password_plain):
        return None
    return user


def register_user(email: str, password_plain: str, name: str, role: str = "user", language: str = "fr"):
    existing = get_user_by_email(email)
    if existing is not None:
        return None
    password_hash_val = hash_password(password_plain)
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users (email, password_hash, name, role, language, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (email, password_hash_val, name, role, language, datetime.now().isoformat()),
        )
        conn.commit()
        row = conn.execute("SELECT id, email, name, role, language FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_user_language(user_id: int, language: str) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE users SET language = ? WHERE id = ?", (language, user_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def change_password(user_id: int, old_password_plain: str, new_password_plain: str) -> bool:
    conn = get_connection()
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return False
        if not verify_password(row["password_hash"], old_password_plain):
            return False
        new_hash = hash_password(new_password_plain)
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
        conn.commit()
        return True
    finally:
        conn.close()


def update_user_avatar(user_id: int, avatar_path: str):
    conn = get_connection()
    try:
        conn.execute("UPDATE users SET avatar = ? WHERE id = ?", (avatar_path, user_id))
        conn.commit()
    finally:
        conn.close()


def list_users():
    conn = get_connection()
    try:
        rows = conn.execute("SELECT id, email, name, role, created_at FROM users ORDER BY id").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_user(user_id: int) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def update_user_role(user_id: int, new_role: str) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CONSULTATIONS
# ---------------------------------------------------------------------------

def save_consultation(consultation: dict) -> int:
    consultation.setdefault("question", "")
    consultation.setdefault("answer", "")
    consultation.setdefault("pdf_path", None)
    consultation.setdefault("language", "fr")
    conn = get_connection()
    try:
        cur = conn.execute(
            """INSERT INTO consultations
               (user_id, crop, environment, location, image_path, user_notes,
                image_description, question, answer, model_name, pdf_path, language, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                consultation.get("user_id"),
                consultation.get("crop", ""),
                consultation.get("environment", ""),
                consultation.get("location"),
                consultation.get("image_path"),
                consultation.get("user_notes", ""),
                consultation.get("image_description"),
                consultation.get("question", ""),
                consultation.get("answer", ""),
                consultation.get("model_name", ""),
                consultation.get("pdf_path"),
                consultation.get("language", "fr"),
                consultation.get("created_at", datetime.now().isoformat()),
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_consultations(limit: int = 10):
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT id, user_id, crop, environment, location, image_path, user_notes,
                      image_description, question, answer, model_name, pdf_path, language, created_at
               FROM consultations ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_consultation_by_id(consultation_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """SELECT id, user_id, crop, environment, location, image_path, user_notes,
                      image_description, question, answer, model_name, pdf_path, language, created_at
               FROM consultations WHERE id = ?""",
            (consultation_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_consultations_by_user(user_id: int, limit: int = 10):
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT id, crop, environment, location, image_path, created_at
               FROM consultations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?""",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# Init on import
init_db()

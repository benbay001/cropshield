# src/db.py
"""
Fonctions d'accès à la base PostgreSQL pour l'application agritech.
- Connexion à PostgreSQL
- Gestion des utilisateurs (test, admin, login)
- Gestion des consultations (sauvegarde, liste, détail)
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

from werkzeug.security import generate_password_hash, check_password_hash


# ---------------------------------------------------------------------------
# CONFIGURATION DE LA BASE
# ---------------------------------------------------------------------------

DATABASE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "agri_agent_rag",
    "user": "postgres",
    "password": "admin",  # à remplacer en production
}


def get_connection():
    """
    Retourne une connexion PostgreSQL.
    À utiliser dans les fonctions d'accès à la base.
    """
    conn = psycopg2.connect(
        host=DATABASE_CONFIG["host"],
        port=DATABASE_CONFIG["port"],
        dbname=DATABASE_CONFIG["dbname"],
        user=DATABASE_CONFIG["user"],
        password=DATABASE_CONFIG["password"],
        cursor_factory=RealDictCursor,
    )
    return conn


# ---------------------------------------------------------------------------
# OUTILS MOTS DE PASSE (hash / vérification)
# ---------------------------------------------------------------------------

def hash_password(password_plain: str) -> str:
    """
    Transforme un mot de passe en hash sécurisé.
    À stocker dans la colonne password_hash de la table users.
    """
    return generate_password_hash(password_plain)


def verify_password(password_hash: str, password_plain: str) -> bool:
    """
    Vérifie si le mot de passe en clair correspond au hash stocké.
    """
    return check_password_hash(password_hash, password_plain)


# ---------------------------------------------------------------------------
# UTILISATEURS
# ---------------------------------------------------------------------------

def create_test_user() -> int:
    """
    Crée un utilisateur de test complet pour satisfaire les contraintes NOT NULL.
    Retourne son id.

    email = 'test@example.com'
    password_hash = hash d'un mot de passe de test
    role = 'user'
    """
    password_plain = "motdepasse_test"
    password_hash = hash_password(password_plain)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (email, password_hash, name, role, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (
                        "test@example.com",
                        password_hash,
                        "Utilisateur test",
                        "user",
                        datetime.now(),
                    ),
                )
                row = cur.fetchone()
                return row["id"]
    finally:
        conn.close()


def get_test_user_id() -> int:
    """
    Retourne l'id de l'utilisateur de test 'test@example.com'.
    Lève une erreur si l'utilisateur n'existe pas.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id
                    FROM users
                    WHERE email = %s;
                    """,
                    ("test@example.com",),
                )
                row = cur.fetchone()
                if row is None:
                    raise RuntimeError("Utilisateur test@example.com introuvable dans users.")
                return row["id"]
    finally:
        conn.close()


def create_default_admin(email: str, password_plain: str, name: str = "Administrateur") -> int:
    """
    Crée un compte admin par défaut avec un mot de passe hashé.
    À appeler une seule fois au début pour créer ton compte administrateur.

    Exemple d'appel :
        create_default_admin("admin@agri.local", "MotDePasseAdmin")
    """
    password_hash = hash_password(password_plain)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (email, password_hash, name, role, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (email, password_hash, name, "admin", datetime.now()),
                )
                row = cur.fetchone()
                return row["id"]
    finally:
        conn.close()


def get_user_by_email(email: str) -> dict | None:
    """
    Récupère un utilisateur à partir de son email.
    Retourne un dict (RealDictRow) ou None.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, email, name, role, password_hash, avatar, language
                    FROM users
                    WHERE email = %s;
                    """,
                    (email,),
                )
                row = cur.fetchone()
                return row
    finally:
        conn.close()


def login(email: str, password_plain: str) -> dict | None:
    """
    Vérifie l'email et le mot de passe.
    Retourne le user (dict) si OK, sinon None.

    Exemple d'utilisation :
        user = login("admin@agri.local", "MotDePasseAdmin")
        if user and user["role"] == "admin":
            # vue admin
    """
    user = get_user_by_email(email)
    if user is None:
        return None

    if not verify_password(user["password_hash"], password_plain):
        return None

    return user


# ---------------------------------------------------------------------------
# CONSULTATIONS
# ---------------------------------------------------------------------------

def save_consultation(consultation: dict) -> int:
    """
    Enregistre une consultation dans la table `consultations`.
    Retourne l'id généré.

    Le dict consultation doit contenir :
    - user_id, crop, environment, location,
      image_path, user_notes, image_description,
      question, answer, model_name, created_at
    """
    # Remplacer les None par des valeurs par défaut pour les colonnes NOT NULL
    consultation.setdefault("question", "")
    consultation.setdefault("answer", "")
    consultation.setdefault("pdf_path", None)
    consultation.setdefault("language", "fr")
    
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO consultations (
                        user_id,
                        crop,
                        environment,
                        location,
                        image_path,
                        user_notes,
                        image_description,
                        question,
                        answer,
                        model_name,
                        pdf_path,
                        language,
                        created_at
                    )
                    VALUES (
                        %(user_id)s,
                        %(crop)s,
                        %(environment)s,
                        %(location)s,
                        %(image_path)s,
                        %(user_notes)s,
                        %(image_description)s,
                        %(question)s,
                        %(answer)s,
                        %(model_name)s,
                        %(pdf_path)s,
                        %(language)s,
                        %(created_at)s
                    )
                    RETURNING id;
                    """,
                    consultation,
                )
                row = cur.fetchone()
                return row["id"]
    finally:
        conn.close()


def list_consultations(limit: int = 10) -> list[dict]:
    """
    Retourne les dernières consultations (limitées).
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, user_id, crop, environment, location,
                           image_path, user_notes, image_description,
                           question, answer, model_name, pdf_path, language, created_at
                    FROM consultations
                    ORDER BY created_at DESC
                    LIMIT %s;
                    """,
                    (limit,),
                )
                rows = cur.fetchall()
                return rows
    finally:
        conn.close()


def get_consultation_by_id(consultation_id: int) -> dict | None:
    """
    Retourne une consultation par son id, ou None si elle n'existe pas.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, user_id, crop, environment, location,
                           image_path, user_notes, image_description,
                           question, answer, model_name, pdf_path, language, created_at
                    FROM consultations
                    WHERE id = %s;
                    """,
                    (consultation_id,),
                )
                row = cur.fetchone()
                return row
    finally:
        conn.close()


def list_consultations_by_user(user_id: int, limit: int = 10) -> list[dict]:
    """
    Retourne les dernières consultations pour un utilisateur donné.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, crop, environment, location,
                           image_path, created_at
                    FROM consultations
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s;
                    """,
                    (user_id, limit),
                )
                return cur.fetchall()
    finally:
        conn.close()

def update_user_credentials(user_id: int, new_email: str | None = None, new_password_plain: str | None = None, new_language: str | None = None):
    """
    Met à jour l'email, le mot de passe et/ou la langue d'un utilisateur.
    - Si new_email est None, l'email n'est pas modifié.
    - Si new_password_plain est None, le mot de passe n'est pas modifié.
    - Si new_language est None, la langue n'est pas modifiée.
    """
    if new_email is None and new_password_plain is None and new_language is None:
        return  # rien à faire

    fields = []
    params = []

    if new_email is not None:
        fields.append("email = %s")
        params.append(new_email)

    if new_password_plain is not None:
        password_hash = hash_password(new_password_plain)
        fields.append("password_hash = %s")
        params.append(password_hash)

    if new_language is not None:
        fields.append("language = %s")
        params.append(new_language)

    params.append(user_id)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    UPDATE users
                    SET {", ".join(fields)}
                    WHERE id = %s;
                    """,
                    tuple(params),
                )
    finally:
        conn.close()


def update_user_language(user_id: int, language: str) -> bool:
    """
    Met à jour la langue d'un utilisateur.
    Retourne True si la mise à jour a réussi.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET language = %s WHERE id = %s RETURNING id;",
                    (language, user_id),
                )
                return cur.fetchone() is not None
    finally:
        conn.close()


def change_password(user_id: int, old_password_plain: str, new_password_plain: str) -> bool:
    """
    Change le mot de passe d'un utilisateur en vérifiant d'abord l'ancien.
    Retourne True si le changement a réussi, False si l'ancien mot de passe est incorrect.
    """
    # On récupère l'utilisateur
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT password_hash
                    FROM users
                    WHERE id = %s;
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return False

                # Vérifier l'ancien mot de passe
                if not verify_password(row["password_hash"], old_password_plain):
                    return False

                # Générer le nouveau hash
                new_hash = hash_password(new_password_plain)

                # Mettre à jour le mot de passe
                cur.execute(
                    """
                    UPDATE users
                    SET password_hash = %s
                    WHERE id = %s;
                    """,
                    (new_hash, user_id),
                )
                return True
    finally:
        conn.close()


def register_user(email: str, password_plain: str, name: str, role: str = "user", language: str = "fr") -> dict | None:
    """
    Inscrit un nouvel utilisateur.
    Retourne le user créé ou None si l'email existe déjà.
    """
    existing = get_user_by_email(email)
    if existing is not None:
        return None

    password_hash = hash_password(password_plain)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (email, password_hash, name, role, language, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id, email, name, role, language;
                    """,
                    (email, password_hash, name, role, language, datetime.now()),
                )
                row = cur.fetchone()
                return dict(row) if row else None
    finally:
        conn.close()


def delete_user(user_id: int) -> bool:
    """
    Supprime un utilisateur par son ID.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM users WHERE id = %s RETURNING id;", (user_id,))
                row = cur.fetchone()
                return row is not None
    finally:
        conn.close()


def list_users() -> list[dict]:
    """
    Retourne tous les utilisateurs (sans le password_hash).
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, email, name, role, created_at FROM users ORDER BY id;"
                )
                return cur.fetchall()
    finally:
        conn.close()


def update_user_role(user_id: int, new_role: str) -> bool:
    """
    Met à jour le rôle d'un utilisateur.
    """
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET role = %s WHERE id = %s RETURNING id;",
                    (new_role, user_id),
                )
                return cur.fetchone() is not None
    finally:
        conn.close()
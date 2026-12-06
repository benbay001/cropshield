# src/demo_roles.py

from src.db import (
    list_consultations_by_user,
    list_consultations,
    get_consultation_by_id,
    get_test_user_id,
)


def show_user_dashboard():
    user_id = get_test_user_id()  # ton utilisateur test
    print(f"=== Tableau de bord UTILISATEUR (user_id={user_id}) ===")
    rows = list_consultations_by_user(user_id)
    if not rows:
        print("Aucune consultation pour cet utilisateur.")
        return
    for row in rows:
        print(
            f"- Consultation #{row['id']} | "
            f"{row['crop']} | {row['environment']} | "
            f"{row['location']} | {row['created_at']}"
        )


def show_admin_dashboard():
    print("=== Tableau de bord ADMINISTRATEUR ===")
    rows = list_consultations()
    if not rows:
        print("Aucune consultation dans la base.")
        return
    for row in rows:
        print(
            f"- ID {row['id']} | user_id={row['user_id']} | "
            f"{row['crop']} | {row['environment']} | "
            f"{row['location']} | {row['created_at']}"
        )


if __name__ == "__main__":
    print("1) Voir la vue UTILISATEUR")
    print("2) Voir la vue ADMINISTRATEUR")
    choix = input("Tape 1 ou 2 puis Entrée : ").strip()
    if choix == "1":
        show_user_dashboard()
    elif choix == "2":
        show_admin_dashboard()
    else:
        print("Choix invalide.")

# src/demo_login.py

from src.db import login, list_consultations_by_user, list_consultations


def show_user_dashboard(user_id: int):
    print(f"=== Tableau de bord UTILISATEUR (user_id={user_id}) ===")
    rows = list_consultations_by_user(user_id)
    if not rows:
        print("Aucune consultation pour cet utilisateur.")
        return
    for row in rows:
        print(
            f"- Consultation #{row['id']} | "
            f"{row['crop']} | {row['environment']} | "
            f"{row['location']} | {row['created_at']}"
        )


def show_admin_dashboard():
    print("=== Tableau de bord ADMINISTRATEUR ===")
    rows = list_consultations()
    if not rows:
        print("Aucune consultation dans la base.")
        return
    for row in rows:
        print(
            f"- ID {row['id']} | user_id={row['user_id']} | "
            f"{row['crop']} | {row['environment']} | "
            f"{row['location']} | {row['created_at']}"
        )


if __name__ == "__main__":
    email = input("Email : ").strip()
    password = input("Mot de passe : ").strip()

    user = login(email, password)
    if user is None:
        print("Identifiants invalides.")
    else:
        print(f"Connecté en tant que {user['name']} (role={user['role']})")
        if user["role"] == "admin":
            show_admin_dashboard()
        else:
            show_user_dashboard(user["id"])
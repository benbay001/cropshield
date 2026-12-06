# src/demo_login.py

from src.db import list_consultations_by_user, list_consultations, get_test_user_id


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
    print("=== DEMO LOGIN SIMPLIFIÉE ===")
    print("Tape 'user' pour simuler un utilisateur simple.")
    print("Tape 'admin' pour simuler un administrateur.")
    role = input("Role (user/admin) : ").strip().lower()

    if role == "user":
        # Pour la démo, on utilise ton utilisateur test (id=2)
        user_id = get_test_user_id()
        print(f"Connecté comme UTILISATEUR (user_id={user_id})")
        show_user_dashboard(user_id)
    elif role == "admin":
        print("Connecté comme ADMINISTRATEUR")
        show_admin_dashboard()
    else:
        print("Role invalide. Tape 'user' ou 'admin'.")
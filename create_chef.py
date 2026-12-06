from src.db import register_user

u = register_user(
    "directeur@antenne.local",
    "Directeur123",
    "Directeur Ecole Maternelle",
    role="chef_d_antenne",
    language="fr"
)

if u:
    print("Compte cree: id=" + str(u["id"]) + ", email=" + u["email"] + ", role=" + u["role"])
else:
    print("Email deja existant ou erreur")

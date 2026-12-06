from typing import Optional
from datetime import datetime

from src.rag_store import ask_admin


def build_admin_question(
    crop: str,
    environment: str,
    user_notes: str,
    image_description: Optional[str] = None,
) -> str:
    """
    Construit une question claire pour le RAG agronomique
    à partir de la culture, du contexte et des symptômes observés.
    """

    observations_parts = []

    if image_description:
        observations_parts.append(f"Observations visuelles (image) : {image_description}.")
    observations_parts.append(f"Observations décrites par l'utilisateur : {user_notes}.")

    observations_text = " ".join(observations_parts)

    question = (
        f"Culture : {crop}. Environnement : {environment}. "
        f"{observations_text} "
        "À partir de ces éléments, quelles sont les maladies possibles, "
        "les symptômes clés à vérifier, et quelles stratégies d’intervention "
        "sont recommandées pour cette culture ?"
    )

    return question


def run_consultation(
    image_path: str,
    crop: str,
    environment: str,
    user_notes: str,
    location: Optional[str] = None,
    user_id: Optional[str] = None,
    image_description: Optional[str] = None,
) -> dict:
    """
    Chaîne complète pour une consultation agronomique :

    1. Construire une question pour le RAG à partir de l'image + des informations.
    2. Appeler ask_admin(question, 'fr') pour obtenir la réponse.
    3. Préparer un objet dict prêt à être enregistré dans PostgreSQL.
    """

    # 1. Construire la question
    question = build_admin_question(
        crop=crop,
        environment=environment,
        user_notes=user_notes,
        image_description=image_description,
    )

    # 2. Appeler le RAG agronomique
    answer = ask_admin(question, "fr")

    # 3. Préparer l'objet consultation
    consultation = {
        "user_id": user_id,
        "crop": crop,
        "environment": environment,
        "location": location,
        "image_path": image_path,
        "user_notes": user_notes,
        "image_description": image_description,
        "question": question,
        "answer": answer,
        "model_name": "llama-3.1-8b-instant",  # tu peux changer dynamiquement si besoin
        "created_at": datetime.utcnow().isoformat(),
    }

    return consultation
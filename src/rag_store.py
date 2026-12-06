"""
rag_store.py
------------

Ce module fournit les fonctions de base pour interroger la base vectorielle Chroma
construite à partir des PDFs admin.

On y trouve :
- le chargement du vector store Chroma (persist_directory),
- la création d'un retriever pour faire des requêtes RAG.

RAG admin : interroger la base Chroma avec Groq.
"""

# Import de la classe Chroma depuis l'intégration LangChain.
# Cet objet représente la base vectorielle stockée dans data/chroma.
from langchain_chroma import Chroma

# Import du type de base des retrievers dans LangChain.
# On l'utilise pour documenter le type de retour de get_retriever.
from langchain_core.retrievers import BaseRetriever

# Import du chemin CHROMA_DIR défini dans config.py.
# C'est le dossier où la base Chroma est persistée (data/chroma).
from .config import CHROMA_DIR
# Import du modèle Groq pour le chat (LangChain + Groq).
from langchain_groq import ChatGroq  # [web:301][web:346]

# On récupère CHROMA_DIR et la clé GROQ_API_KEY depuis config.py
from .config import CHROMA_DIR, GROQ_API_KEY  # (assure-toi que GROQ_API_KEY est bien défini dans config.py)




def get_vector_store() -> Chroma:
    """
    Recharge le vector store Chroma à partir du dossier CHROMA_DIR.

    - Si le dossier n'existe pas, il est créé.
    - On suppose que l'ingestion (ingestion_admin.py) a déjà été lancée
      et que data/chroma contient les données persistées.

    Retour :
    - Un objet Chroma connecté au dossier persist_directory.
    """
    # S'assure que le dossier de la base vectorielle existe
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    # Création / rechargement du vector store Chroma,
    # en pointant vers le dossier persist_directory.
    vector_store = Chroma(
        persist_directory=str(CHROMA_DIR),
    )

    return vector_store


def get_retriever(k: int = 4) -> BaseRetriever:
    """
    Crée et renvoie un retriever basé sur Chroma.

    Paramètres :
    - k : nombre de documents pertinents à récupérer pour chaque question.

    Retour :
    - un objet BaseRetriever (VectorStoreRetriever) qui s'utilise
      avec la méthode invoke(query) pour obtenir une liste de Documents.
    """
    # On récupère le vector store Chroma déjà chargé
    vector_store = get_vector_store()

    # On transforme le vector store en retriever.
    # search_kwargs={"k": k} indique combien de documents renvoyer par requête.
    retriever = vector_store.as_retriever(
        search_kwargs={"k": k},
    )

    return retriever


def get_llm() -> ChatGroq:
    """
    Crée et renvoie un modèle de chat Groq via LangChain.

    La clé GROQ_API_KEY doit être définie dans config.py (via les variables d'environnement).
    """
    if GROQ_API_KEY is None:
        raise ValueError("GROQ_API_KEY n'est pas définie. Vérifie ton fichier .env ou config.py.")

    # Choix du modèle Groq.
    # Évite les modèles dépréciés (comme llama-3.3-70b-versatile annoncé en fin de vie en 2026).
    # Ici on peut utiliser un modèle Llama-3 ou GPT-OSS encore supporté. [web:351][web:354][web:356]
    llm = ChatGroq(
        groq_api_key=GROQ_API_KEY,
        model="llama-3.1-8b-instant",  # à ajuster selon les modèles disponibles dans ton compte Groq [web:351][web:354]
        temperature=0.2,               # réponses plus stables pour un usage agronomique
    )

    return llm

def ask_admin(question: str, language: str = "fr") -> str:
    """
    Pose une question à la base admin (PDFs) en utilisant RAG + Groq.

    Étapes :
    1. Utilise le retriever pour récupérer les documents pertinents.
    2. Construit un contexte textuel à partir des page_content.
    3. Appelle le LLM Groq avec un prompt agronomique.
    4. Retourne la réponse dans la langue demandée.

    Paramètres :
    - question : question de l'utilisateur.
    - language : langue de réponse ("fr", "en", etc.).

    Retour :
    - texte de réponse généré par le LLM.
    """
    # 1. Récupérer les documents pertinents
    retriever = get_retriever(k=4)
    docs = retriever.invoke(question)  # nouvelle API : invoke() retourne list[Document] [web:345][web:348]

    if not docs:
        return "Je n'ai trouvé aucune information pertinente dans la documentation admin pour cette question."

    # 2. Construire le contexte à partir des page_content
    context = "\n\n".join(doc.page_content for doc in docs)

    # 3. Construire les instructions de langue
    if language.lower().startswith("fr"):
        language_instruction = "Réponds en français, avec un vocabulaire agronomique simple et pratique."
    elif language.lower().startswith("en"):
        language_instruction = "Answer in English, using clear and practical agronomic language."
    else:
        # Langue inconnue, on se rabat sur le français
        language_instruction = "Réponds en français, avec un vocabulaire agronomique simple et pratique."

    # 4. Construire les messages pour le LLM Groq [web:301][web:346][web:304]
    system_prompt = (
        " Tu es un assistant agronomique."
        "Réponds uniquement à partir du contexte fourni."

         "Si une information n’est pas dans le contexte, dis-le clairement."
         "Réponds en français, de façon claire, concise et structurée."

        "Format de réponse :"
        "1. Maladies principales"
        "2. Symptômes ou signes clés"
        "3. Stratégies d’inte rvention"
        "4. Remarque importante"

        "Règles :"
        "- N’invente rien."
        "- Ne répète pas inutilement."
        "- Utilise des puces courtes."
        "- Si le contexte contient plusieurs maladies, liste-les séparément."
        "- Donne une réponse pratique et orientée terrain."
    )

    user_prompt = (
        f"{language_instruction}\n\n"
        f"Question de l'utilisateur :\n{question}\n\n"
        "Extraits de la documentation (contexte) :\n"
        f"{context}\n\n"
        "À partir de ces extraits, donne une réponse structurée et pratique pour un agriculteur."
    )

    llm = get_llm()

    # 5. Appel du LLM : on lui passe les messages système + utilisateur
    response = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )

    # 6. Extraire le texte de la réponse (content)
    # Dans la plupart des intégrations LangChain, response contient un message avec .content [web:301][web:304]
    try:
        return response.content
    except AttributeError:
        # Si la structure est différente, on retourne une représentation texte
        return str(response)


def build_admin_question(
    crop: str,
    environment: str,
    user_notes: str,
    image_description: str | None = None,
) -> str:
    """
    Construit une question claire pour le RAG agronomique
    à partir de la culture, du contexte et des symptômes observés.
    """

    # Partie qui décrit les observations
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
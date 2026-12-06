"""
config.py
---------

Ce module centralise :
- les chemins importants du projet (dossiers data, pdfs, chroma),
- le chargement du fichier .env,
- l'accès aux variables d'environnement (API keys, etc.).

L'objectif est que TOUT le projet utilise ces constantes,
pour éviter de dupliquer les chemins partout dans le code.
"""

from pathlib import Path
from dotenv import load_dotenv
import os

# Chemin de base du projet (racine : agri_agent_rag/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Chargement du fichier .env à la racine
load_dotenv(BASE_DIR / ".env")

# Dossier "data" dans la racine du projet
DATA_DIR = BASE_DIR / "data"

# Dossier où les PDF "admin" (référence agronomique) seront stockés.
# Par défaut : data/pdfs_admin
PDFS_ADMIN_DIR = Path(os.getenv("ADMIN_PDFS_DIR", DATA_DIR / "pdfs_admin"))

# Dossier où Chroma stocke sa base vectorielle (persist_directory).
# Par défaut : data/chroma
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", DATA_DIR / "chroma"))

# Clé API Groq (pour le LLM, qu'on utilisera dans les étapes suivantes)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Fournisseur LLM : "groq" (défaut) ou "xai" (Grok / xAI).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")

# Clé API xAI (utilisée uniquement si LLM_PROVIDER=xai).
XAI_API_KEY = os.getenv("XAI_API_KEY")

# Modèle xAI par défaut (API compatible OpenAI : https://api.x.ai/v1).
XAI_MODEL = os.getenv("XAI_MODEL", "grok-4.7")

# NOTE : plus tard, on pourra ajouter ici :
# - les paramètres de connexion PostgreSQL
# - d'autres variables globales (nom de collection Chroma, etc.)
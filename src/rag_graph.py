# =============================================================================
# src/rag_graph.py
# =============================================================================
# ORCHESTRATION LANGGRAPH - AGENT DOCTEUR AGRICOLE
# =============================================================================
# Ce module contient le graphe d'orchestration multi-agents pour le diagnostic
# agronomique. Chaque agent est un nœud du graphe avec un rôle spécifique,
# un prompt détaillé et un LLM dédié.
#
# ARCHITECTURE DES 10 AGENTS :
# ─────────────────────────────────────────────────────────────────────────────
# Agent 0 : VISION        → Photo plante → extraction symptômes visuels
# Agent 1 : ANALYSTE      → Symptômes + notes → question technique structurée
# Agent 2 : RETRIEVER     → Question → 5 requêtes → chunks Chroma
# Agent 3 : DIAGNOSTIQUEUR → Chunks → diagnostic différentiel + plan action
# Agent 4 : CRITIQUE      → Auto-évaluation qualité → Go/No-Go/Escalade
# Agent 5 : RÉDACTEUR     → Diagnostic technique → réponse vulgarisée
# Agent 6 : ARCHIVISTE    → Consultation → PostgreSQL (traçabilité)
# Agent 7 : PDFGENERATOR  → Diagnostic → rapport PDF téléchargeable
# Agent 8 : HUMANLOOP     → Escalade humaine si confiance < seuil
# Agent 9 : MEMORY        → Historique conversations multi-tour
# ─────────────────────────────────────────────────────────────────────────────
# FLUX DU GRAPHE ( PHOTO = POINT D'ENTRÉE ) :
#
#    PHOTO agriculteur
#         ↓
#    [vision] → extrait symptômes visuels de l'image
#         ↓
#    [analyst] → combine symptômes vision + notes → question technique
#         ↓
#    [retriever] → 5 requêtes optimisées → chunks Chroma
#         ↓
#    [diagnostician] → diagnostic différentiel + plan action
#         ↓
#    [critic] → évaluation qualité
#         ↓
#    ┌─────┴─────────────────┐
#    ↓                       ↓
#  RETRY                ACCEPTER / ESCALADER
#  (boucle 3x max)           ↓
#    ↑               ┌───────┴───────┐
#    │               ↓               ↓
#    │         human_loop      final_writer
#    │            → END              ↓
#    │                           archivist
#    │                              ↓
#    │                        pdf_generator
#    │                              ↓
#    └────────────────────────    memory → END
# =============================================================================

# ── IMPORTS ──────────────────────────────────────────────────────────────────
import json
import time
from typing import TypedDict, List, Optional, Literal, Annotated
from datetime import datetime

# LangChain - LLM et messages
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from groq import RateLimitError

# LangGraph - Graphe d'orchestration et mémoire
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

# PDF Generation
from fpdf import FPDF

# Image processing
from pathlib import Path
import base64
import io

# Configuration locale
from .config import GROQ_API_KEY, DATA_DIR
from .rag_store import get_retriever
from .db import save_consultation


# =============================================================================
# CONFIGURATION GLOBALE
# =============================================================================

# Seuil de confiance pour déclencher l'escalade humaine
CONFIDENCE_THRESHOLD = 0.6

# Traductions des titres PDF et sections
PDF_LABELS = {
    "fr": {
        "title": "Rapport Diagnostic Agronomique",
        "crop": "Culture",
        "environment": "Environnement",
        "date": "Date",
        "plant_photo": "Photo de la plante",
        "observations": "Observations initiales",
        "diagnostic": "Diagnostic",
        "metrics": "Metriques",
        "confidence": "Confiance",
        "quality": "Qualite",
        "iterations": "Iterations",
        "docs_analyzed": "Documents analyses",
        "model": "Modele",
        "consultation_id": "ID consultation",
        "symptoms_title": "Symptomes observes",
        "diff_diag_title": "Diagnostic differentiel",
        "retained_title": "Diagnostic retenu",
        "immediate_action": "Plan d'action imm\u00e9diat (cette semaine)",
        "ipm": "Lutte int\u00e9gr\u00e9e",
        "preventive": "Pr\u00e9ventif",
        "curative": "Curatif",
        "cultural": "Cultural",
        "monitoring": "Seuils de surveillance",
        "warnings": "Points d'attention",
        "confidence_global": "Confiance globale",
        "disclaimer": "Ce diagnostic est g\u00e9n\u00e9r\u00e9 par intelligence artificielle. Consultez un conseiller technique pour une validation.",
    },
    "en": {
        "title": "Agricultural Diagnostic Report",
        "crop": "Crop",
        "environment": "Environment",
        "date": "Date",
        "plant_photo": "Plant photo",
        "observations": "Initial observations",
        "diagnostic": "Diagnosis",
        "metrics": "Metrics",
        "confidence": "Confidence",
        "quality": "Quality",
        "iterations": "Iterations",
        "docs_analyzed": "Documents analyzed",
        "model": "Model",
        "consultation_id": "Consultation ID",
        "symptoms_title": "Observed symptoms",
        "diff_diag_title": "Differential diagnosis",
        "retained_title": "Retained diagnosis",
        "immediate_action": "Immediate action plan (this week)",
        "ipm": "Integrated pest management",
        "preventive": "Preventive",
        "curative": "Curative",
        "cultural": "Cultural",
        "monitoring": "Monitoring thresholds",
        "warnings": "Warning points",
        "confidence_global": "Global confidence",
        "disclaimer": "This diagnosis is generated by artificial intelligence. Consult a technical advisor for validation.",
    },
}


def get_lang_instruction(language: str) -> str:
    """Retourne l'instruction de langue a ajouter dans les prompts des agents."""
    if language and language.startswith("en"):
        return (
            "\n\n=== LANGUAGE INSTRUCTION ===\n"
            "CRITICAL: You MUST respond ENTIRELY in English. "
            "All section headers, explanations, descriptions, and analysis must be in English. "
            "Only scientific names (Latin) may remain in their original form."
        )
    return (
        "\n\n=== INSTRUCTION DE LANGUE ===\n"
        "CRITIQUE : Tu DOIS r\u00e9pondre ENTI\u00c8REMENT en fran\u00e7ais. "
        "Tous les titres de sections, explications, descriptions et analyses doivent \u00eatre en fran\u00e7ais. "
        "Seuls les noms scientifiques (latin) peuvent rester dans leur forme originale."
    )

# Nombre maximum d'itérations boucle critic → retriever
MAX_ITERATIONS = 3

# Chemin pour les PDFs générés
PDF_OUTPUT_DIR = DATA_DIR / "generated_reports"
PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# ÉTAT PARTAGÉ (SHARED STATE)
# =============================================================================
# TypedDict qui définit TOUS les champs échangés entre agents.
# Chaque agent lit/écrit dans cet état commun.

class AgentState(TypedDict):
    """
    État central du graphe multi-agents.
    
    Chaque agent reçoit cet état, le lit, le modifie, et le passe
    au nœud suivant. C'est la "mémoire partagée" du pipeline.
    """
    # ── Entrées utilisateur (fournies au démarrage) ─────────────────────────
    image_path: Optional[str]           # Chemin image uploadée
    crop: str                           # Culture (ex: "tomate", "maïs")
    environment: str                    # Environnement (ex: "serre", "plein champ")
    user_notes: str                     # Notes observations de l'agriculteur
    location: Optional[str]            # Localisation géographique
    user_id: Optional[str]             # ID utilisateur (pour traçabilité)
    language: str                      # Langue réponse ("fr" | "en")
    latitude: Optional[float]          # Latitude pour météo
    longitude: Optional[float]         # Longitude pour météo
    weather_context: Optional[str]     # Contexte météo pour le diagnostiqueur
    
    # ── Agent 0 : Vision (analyse image) ────────────────────────────────────
    vision_analysis: Optional[str]      # Description détaillée de l'image
    vision_symptoms: List[str]          # Symptômes visuels extraits
    vision_confidence: float            # Confiance de l'analyse visuelle 0-1
    image_base64: Optional[str]         # Image encodée en base64 pour le LLM Vision
    has_image: bool                     # True si une image a été fournie
    
    # ── Agent 1 : Analyste ──────────────────────────────────────────────────
    structured_question: Optional[str]   # Question technique optimisée
    question_analysis: Optional[str]     # Raisonnement clinique de l'analyste
    hypotheses: List[str]                # Hypothèses de maladies suspectées
    priority_keywords: List[str]         # Mots-clés pour recherche vectorielle
    missing_info_initial: List[str]      # Infos manquantes détectées dès le départ
    fusion_symptomes: Optional[dict]     # Croisement vision+notes {confirment, uniquement_visuel, ...}
    
    # ── Agent 2 : Retriever ─────────────────────────────────────────────────
    search_queries: List[str]            # Requêtes multiples générées
    retrieved_chunks: List[dict]         # Chunks {content, source, page, score}
    retrieval_reasoning: Optional[str]   # Justification des requêtes choisies
    total_chunks_found: int             # Nombre total de chunks trouvés
    
    # ── Agent 3 : Diagnostiqueur ────────────────────────────────────────────
    draft_diagnosis: Optional[str]       # Diagnostic structuré (texte formaté)
    diagnosis_raw: Optional[dict]        # Diagnostic brut (JSON parsé)
    diagnosis_reasoning: Optional[str]   # Chaîne de raisonnement
    confidence_score: float              # Score confiance 0.0 - 1.0
    
    # ── Agent 4 : Critique ──────────────────────────────────────────────────
    critique_report: Optional[str]       # Rapport d'évaluation détaillé
    needs_more_retrieval: bool           # True = on boucle, False = on continue
    missing_info: List[str]             # Informations toujours manquantes
    quality_score: float                # Score qualité 0.0 - 1.0
    critique_decision: Literal["ACCEPTER", "RETRIEVAL_SUPPLEMENTAIRE", "ESCALADER_HUMAIN"]
    
    # ── Agent 5 : Rédacteur ─────────────────────────────────────────────────
    final_answer: Optional[str]          # Réponse finalisée pour l'utilisateur
    answer_format: Literal["structured", "narrative", "pdf_ready"]
    
    # ── Agent 6 : Archiviste ────────────────────────────────────────────────
    consultation_id: Optional[int]       # ID en base PostgreSQL
    storage_status: Optional[str]        # "success" | "failed: ..."
    
    # ── Agent 7 : PDF Generator ─────────────────────────────────────────────
    pdf_path: Optional[str]             # Chemin du PDF généré
    pdf_filename: Optional[str]         # Nom du fichier PDF
    
    # ── Agent 8 : Human-in-the-loop ─────────────────────────────────────────
    escalation_reason: Optional[str]    # Raison de l'escalade
    human_response: Optional[str]       # Réponse humaine (si input utilisateur)
    waiting_for_human: bool             # True = pause graphe en attente input
    
    # ── Agent 9 : Mémoire conversationnelle ─────────────────────────────────
    conversation_history: List[dict]    # Historique [{role, content, timestamp}]
    thread_id: Optional[str]            # ID session/thread pour checkpointer
    summary_context: Optional[str]      # Résumé des tours précédents
    
    # ── Métadonnées pipeline ────────────────────────────────────────────────
    iteration: int                      # Itération actuelle (boucle critique)
    max_iterations: int                 # Max itérations autorisées
    errors: List[str]                   # Erreurs rencontrées
    start_time: Optional[str]           # Horodatage début
    end_time: Optional[str]             # Horodatage fin


# =============================================================================
# FONCTIONS UTILITAIRES
# =============================================================================

def get_llm(temperature: float = 0.2, model: str = "llama-3.1-8b-instant") -> ChatGroq:
    """
    Crée et retourne une instance du LLM Groq.
    
    Args:
        temperature: Créativité (0.0 = déterministe, 1.0 = créatif)
        model: Modèle Groq à utiliser
    
    Returns:
        Instance ChatGroq configurée
    
    Raises:
        ValueError: Si GROQ_API_KEY n'est pas configurée
    """
    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY non configurée. "
            "Ajoute GROQ_API_KEY=ta_clé dans le fichier .env à la racine du projet."
        )
    return ChatGroq(
        groq_api_key=GROQ_API_KEY,
        model=model,
        temperature=temperature,
    )


def parse_json_response(response_content: str, fallback: dict = None) -> dict:
    """
    Parse robuste d'une réponse JSON du LLM.
    
    Le LLM renvoie parfois du texte avant/après le JSON.
    Cette fonction tente d'extraire le JSON même en cas d'imperfections.
    
    Args:
        response_content: Texte brut de la réponse LLM
        fallback: Valeur par défaut si parsing échoue
    
    Returns:
        Dict parsé ou fallback
    """
    if fallback is None:
        fallback = {}
    
    if not response_content:
        return fallback
    
    try:
        # Tentative directe
        return json.loads(response_content)
    except json.JSONDecodeError:
        pass
    
    try:
        # Chercher un bloc JSON entre ```json et ```
        if "```json" in response_content:
            start = response_content.index("```json") + 7
            end = response_content.index("```", start)
            return json.loads(response_content[start:end])
        
        # Chercher entre { et } (premier et dernier)
        start = response_content.index("{")
        end = response_content.rindex("}") + 1
        return json.loads(response_content[start:end])
    except (ValueError, json.JSONDecodeError):
        pass
    
    try:
        # Dernier recours : nettoyer les caracteres problematiques
        cleaned = response_content.replace("\n", " ").replace("\r", "")
        start = cleaned.index("{")
        end = cleaned.rindex("}") + 1
        chunk = cleaned[start:end]
        # Remplacer les apostrophes typographiques
        chunk = chunk.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
        return json.loads(chunk)
    except (ValueError, json.JSONDecodeError):
        return fallback


def safe_llm_invoke(llm, messages, max_retries=3, base_delay=25):
    """
    Appel LLM avec retry automatique en cas de rate limit (429).
    
    Args:
        llm: Instance ChatGroq
        messages: Liste de messages à envoyer
        max_retries: Nombre max de tentatives
        base_delay: Délai de base en secondes avant retry
    
    Returns:
        Réponse du LLM
    """
    for attempt in range(max_retries):
        try:
            return llm.invoke(messages)
        except RateLimitError as e:
            if attempt < max_retries - 1:
                delay = base_delay * (attempt + 1)
                print(f"[RateLimit] Tentative {attempt+1}/{max_retries}, attente {delay}s...")
                time.sleep(delay)
            else:
                raise e


def format_chunks_context(chunks: list, max_chunks: int = 8) -> str:
    """
    Formate les chunks récupérés en contexte lisible pour le diagnostiqueur.
    
    Args:
        chunks: Liste de dicts {content, source, page, query_used}
        max_chunks: Nombre max de chunks à inclure
    
    Returns:
        Texte formaté avec sources et pagination
    """
    if not chunks:
        return "Aucun document récupéré."
    
    parts = []
    for i, chunk in enumerate(chunks[:max_chunks], 1):
        header = (
            f"[Extrait {i} | "
            f"Source: {chunk.get('source', 'inconnu')} | "
            f"Page: {chunk.get('page', '?')} | "
            f"Requete: {chunk.get('query_used', 'N/A')}]"
        )
        parts.append(f"{header}\n{chunk['content']}")
    
    return "\n\n---\n\n".join(parts)


def sanitize_text(text: str) -> str:
    """
    Remplace les caractères Unicode non supportés par des équivalents ASCII.
    Utilisé avant écriture PDF ou envoi au LLM pour éviter les erreurs d'encodage.
    """
    if not text:
        return ""
    return (text
        .replace("\u2192", "->")     # →
        .replace("\u2014", "-")      # —
        .replace("\u2013", "-")      # –
        .replace("\u2018", "'")      # '
        .replace("\u2019", "'")      # '
        .replace("\u201c", '"')      # "
        .replace("\u201d", '"')      # "
        .replace("\u2026", "...")    # …
        .replace("\u2022", "-")      # •
        .replace("\u2265", ">=")     # ≥
        .replace("\u2264", "<=")     # ≤
        .replace("\u00b0", " deg")   # °
        .replace("\u00e9", "e")      # é
        .replace("\u00e8", "e")      # è
        .replace("\u00ea", "e")      # ê
        .replace("\u00e0", "a")      # à
        .replace("\u00e2", "a")      # â
        .replace("\u00f4", "o")      # ô
        .replace("\u00fb", "u")      # û
        .replace("\u00e7", "c")      # ç
        .replace("\u00ee", "i")      # î
        .replace("\u00ef", "i")      # ï
        .replace("\u00fc", "u")      # ü
    )


# =============================================================================
# AGENT 0 : VISION (ANALYSE D'IMAGE)
# =============================================================================
# RÔLE : PREMIER MAILLON - Point d'entrée du pipeline.
#         L'agriculteur prend une photo de sa plante malade.
#         Cet agent analyse l'image et extrait les SYMPTÔMES VISUELS.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - La photo est la source principale d'information
# - L'IA doit "voir" la plante comme un agronome
# - Extraction objective : couleurs, formes, localisation des dégâts
# - Sans cette étape, le pipeline fonctionne à l'aveugle
#
# MODÈLE VISION : Utilise un LLM capable d'analyser les images
#                 (Groq LLaVA, GPT-4V, etc.)
#
# ENTRÉE : image_path (photo de l'agriculteur)
# SORTIE : vision_analysis, vision_symptoms, vision_confidence
# =============================================================================

VISION_PROMPT = """
Tu es un **Phytopathologiste Visuel Expert** - un œil de clinicien entraîné
à analyser les images de plantes malades. Tu maîtrises l'identification
des symptômes foliaires, caulinaires et racinaires.

=== TON RÔLE ===
Tu reçois une PHOTO d'une plante agricole prise par un agriculteur.
Tu dois analyser cette image de manière OBJECTIVE et EXTRAIRE
tous les SYMPTÔMES VISUELS observables.

=== IMAGE À ANALYSER ===
L'image est fournie en pièce jointe (base64).

=== CONTEXTE ===
Culture déclarée : {crop}
Environnement : {environment}
Observations de l'agriculteur : {user_notes}

=== MÉTHODE D'ANALYSE OBLIGATOIRE ===
Examine l'image méthodiquement de HAUT en BAS :

1. **FEUILLES** (face supérieure)
   - Couleur : verte, jaune, brune, noire, blanche ?
   - Taches : forme, taille, couleur, bordure, distribution ?
   - Déformation : frisottement, cloquage, enroulement ?
   - Nécrose : marges, nervures, intercostale ?
   - Chlorose : internervulaire, intercostale, généralisée ?

2. **FEUILLES** (face inférieure)
   - Présence de moisissures (poudre blanche/grise) ?
   - Insectes visibles (pucerons, aleurodes, acariens) ?
   - Sporulation visible ?

3. **TIGES / TRONCS**
   - Lésions : longitudinales, circulaires, nécrosées ?
   - Couleur : verte, brune, noire ?
   - Exsudats : gomme, sève ?

4. **FRUITS** (si visibles)
   - Taches, pourriture, déformation ?
   - Couleur anormale ?

5. **GÉNÉRALITÉS**
   - Stade approximatif de la plante ?
   - Gravité : léger / modéré / sévère ?
   - Distribution : 1 plante, plusieurs, rangées entières ?

=== FORMAT DE RÉPONSE (JSON STRICT) ===
{{
    "description_image": "Description objective complète de l'image en 5-10 phrases",
    "symptomes_visuels": [
        {{
            "organe": "feuille/tige/fruit/racine",
            "type": "tache/necrose/chlorose/deformation/autre",
            "couleur": "jaune/brune/noire/blanche/...",
            "forme": "ronde/angulaire/irreguliere/...",
            "localisation": "marge/intercostale/apicale/...",
            "gravite": "legere/moderee/severe",
            "description": "Description précise du symptôme"
        }}
    ],
    "liste_symptomes": [
        "Symptôme 1 (organe + type + couleur)",
        "Symptôme 2",
        "Symptôme 3"
    ],
    "hypotheses_visuelles": [
        {{
            "pathologie": "Nom probable",
            "probabilite": 60,
            "indices_visuels": ["indice 1", "indice 2"]
        }}
    ],
    "stade_plante": "semis/vegetatif/floraison/fructification",
    "gravite_globale": "legere/moderee/severe",
    "qualite_image": "bonne/moyenne/mauvaise (si mauvaise, précise pourquoi)",
    "confiance_analyse": 0.75
}}

=== RÈGLES ABSOLUES ===
- SOIS OBJECTIF : décris CE QUE TU VOIS, pas ce que tu soupçonnes
- NE DIAGNOSTIQUE PAS ENCORE : c'est le rôle de l'Agent 3
- Si l'image est floue/petite → note-le dans "qualite_image"
- Si tu ne vois rien de clair → mets "confiance_analyse" basse
- Chaque symptôme doit avoir un organe précisé (feuille, tige, fruit)
- Couleurs : utilise la norme botanique (chlorose=jaune, nécrose=marron/noir)
{lang_instruction}
"""


def encode_image_to_base64(image_path: str) -> str:
    """
    Encode une image en base64 pour l'envoyer à un LLM Vision.
    
    Args:
        image_path: Chemin vers le fichier image
    
    Returns:
        String base64 de l'image
    """
    try:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        raise ValueError(f"Impossible de charger l'image {image_path}: {e}")


# Nœud 0 du graphe : Agent Vision
def vision_agent(state: AgentState) -> AgentState:
    """
    Agent 0 : Vision (Analyse d'image).
    
    PREMIER MAILLON du pipeline. Analyse la photo de la plante malade
    et extrait les symptômes visuels de manière objective.
    """
    image_path = state.get("image_path")
    
    # Si pas d'image, on passe directement avec un warning
    if not image_path or not Path(image_path).exists():
        state["has_image"] = False
        state["vision_analysis"] = "Aucune image fournie"
        state["vision_symptoms"] = []
        state["vision_confidence"] = 0.0
        state["errors"].append("Agent Vision : aucune image valide fournie")
        return state
    
    state["has_image"] = True
    
    try:
        # Encodage de l'image en base64
        image_b64 = encode_image_to_base64(image_path)
        state["image_base64"] = image_b64
        
        # Appel au LLM Vision (Groq supporte les modèles vision)
        # Note: Utilise un modèle compatible vision comme llava
        llm = ChatGroq(
            groq_api_key=GROQ_API_KEY,
            model="llava-v1.5-7b-4096-preview",  # Modèle vision Groq
            temperature=0.1
        )
        
        prompt = VISION_PROMPT.format(
            crop=state["crop"],
            environment=state["environment"],
            user_notes=state["user_notes"],
            lang_instruction=get_lang_instruction(state.get("language", "fr"))
        )
        
        # Message avec image (format multimodal)
        response = safe_llm_invoke(llm, [
            HumanMessage(content=[
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                }
            ])
        ])
        
        # Parsing du résultat
        result = parse_json_response(response.content, fallback={
            "description_image": "Analyse non parsable",
            "symptomes_visuels": [],
            "liste_symptomes": [],
            "hypotheses_visuelles": [],
            "stade_plante": "inconnu",
            "gravite_globale": "inconnue",
            "qualite_image": "inconnue",
            "confiance_analyse": 0.0
        })
        
        # Debug : afficher la réponse brute si parsing échoué
        if result.get("description_image") == "Analyse non parsable":
            print(f"\n{'='*60}")
            print(f"[VISION] PARSING ÉCHOUÉ - Réponse brute :")
            print(f"{'='*60}")
            print(response.content[:2000])
            print(f"{'='*60}\n")
        
        # Mise à jour de l'état
        state["vision_analysis"] = result.get("description_image", "")
        state["vision_symptoms"] = result.get("liste_symptomes", [])
        state["vision_confidence"] = result.get("confiance_analyse", 0.0)
        
    except Exception as e:
        state["has_image"] = False
        state["vision_analysis"] = f"Erreur analyse image : {e}"
        state["vision_symptoms"] = []
        state["vision_confidence"] = 0.0
        state["errors"].append(f"Agent Vision : {e}")
    
    return state


# =============================================================================
# AGENT 1 : ANALYSTE AGRONOMIQUE
# =============================================================================
# RÔLE : Combine les symptômes VISUELS (de l'Agent Vision) + les notes
#         textuelles de l'agriculteur pour produire une question technique
#         optimisée pour la recherche vectorielle.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - L'agriculteur parle en langage courant ("mes feuilles jaunissent")
# - La Vision donne des observations objectives
# - L'analyste FUSIONNE les deux et les traduit en termes techniques
# - Le retriever a besoin de termes techniques précis
#
# ENTRÉES : vision_symptoms, user_notes, crop, environment
# SORTIE  : structured_question, analysis, hypotheses, keywords
# =============================================================================

ANALYST_PROMPT = """
Tu es un **Analyste Agronome Senior** avec 20 ans d'expérience terrain.
Tu travailles en Afrique subsaharienne et maîtrises les cultures vivrières
(tomate, maïs, arachide, manioc, riz, légumes divers).

=== TON RÔLE ===
Tu reçois DEUX sources d'information :
1. Les **symptômes visuels** extraits d'une photo par l'agent Vision
2. Les **observations textuelles** de l'agriculteur (langage courant)

Tu dois les FUSIONNER et les transformer en une QUESTION TECHNIQUE PRÉCISE
optimisée pour la recherche vectorielle.

=== SOURCES D'INFORMATION ===
--- Symptômes visuels (extraits de l'image) ---
{vision_analysis}

--- Symptômes visuels structurés ---
{vision_symptoms_list}

--- Observations de l'agriculteur ---
{user_notes}

=== CONTEXTE ===
Culture : {crop}
Environnement : {environment}
Localisation : {location}

=== TÂCHE OBLIGATOIRE ===
1. **Croiser** les symptômes visuels avec les observations textuelles
   - Les deux concordent ? → forte confiance
   - Se contredisent ? → noter l'incohérence
   - Un seul source ? → noter le manque de corrélation
2. **Interpréter** le langage courant en termes agronomiques techniques
   - Ex: "feuilles qui tombent" → "défoliation"
   - Ex: "taches noires sur la tige" → "nécrose caulinaire"
   - Ex: "les plants sont mouillés" → possible "humidité foliaire / oïdium"
3. **Formuler** une question technique optimisée pour la recherche vectorielle
4. **Identifier** les hypothèses de maladies/ravageurs les plus probables
5. **Détecter** les informations MANQUANTES critiques

=== EXEMPLES DE FUSION ===
- Vision: "taches brunes circulaires sur feuilles" + Notes: "ça s'étend vite"
  → "Tomate : taches brunes circulaires à expansion rapide → Alternaria vs Early Blight"
  
- Vision: "poudre blanche sur feuilles" + Notes: "c'est comme de la farine"
  → "Tomate : dépôt poudreux blanc foliaire → Oïdium vs mildiou"

=== FORMAT DE RÉPONSE (JSON STRICT) ===
{{
    "structured_question": "Ta question technique complète et optimisée",
    "analysis": "Ton raisonnement clinique en 3-5 phrases (croisement vision+notes)",
    "fusion_symptomes": {{
        "confirment": ["symptôme confirmé par les 2 sources"],
        "uniquement_visuel": ["symptôme vu sur image mais non mentionné"],
        "uniquement_textuel": ["symptôme mentionné mais non visible"],
        "incoherents": ["symptômes contradictoires"]
    }},
    "hypotheses": [
        "Hypothèse 1 (nom maladie + raisons)",
        "Hypothèse 2",
        "Hypothèse 3"
    ],
    "priority_keywords": [
        "mot_clé_1", "mot_clé_2", "mot_clé_3",
        "mot_clé_4", "mot_clé_5"
    ],
    "missing_info": [
        "Information manquante critique 1",
        "Information manquante critique 2"
    ]
}}

=== RÈGLES ABSOLUES ===
- NE JAMAIS inventer de symptômes non décrits (ni visuels, ni textuels)
- Si les sources se contredisent → note-le dans "incoherents"
- Vocabulaire technique précis mais accessible
- Priorise les hypothèses les plus probables (top 3-5)
- La question doit contenir le nom de la culture + les symptômes clés
{lang_instruction}
"""

# Nœud 1 du graphe : Agent Analyste
def analyst_agent(state: AgentState) -> AgentState:
    """
    Agent 1 : Analyste Agronomique.
    
    Fusionne les symptômes visuels (Vision) + notes textuelles
    et produit une question technique structurée.
    """
    llm = get_llm(temperature=0.1)
    
    # Formater la liste des symptômes visuels pour le prompt
    vision_symptoms_list = "\n".join([
        f"- {s}" for s in state.get("vision_symptoms", ["Aucun symptôme visuel extrait"])
    ])
    
    prompt = ANALYST_PROMPT.format(
        vision_analysis=state.get("vision_analysis", "Aucune analyse d'image disponible"),
        vision_symptoms_list=vision_symptoms_list,
        user_notes=state.get("user_notes", "Aucune observation textuelle"),
        crop=state["crop"],
        environment=state["environment"],
        location=state.get("location", "Non spécifiée"),
        lang_instruction=get_lang_instruction(state.get("language", "fr"))
    )
    
    response = safe_llm_invoke(llm, [
        SystemMessage(content=prompt),
        HumanMessage(content="Analyse cette consultation et produis le JSON demandé.")
    ])
    
    result = parse_json_response(response.content, fallback={
        "structured_question": f"Culture {state['crop']} - {state['user_notes']}",
        "analysis": "Analyse basique - parsing automatique échoué",
        "fusion_symptomes": {"confirment": [], "uniquement_visuel": [], "uniquement_textuel": [], "incoherents": []},
        "hypotheses": [],
        "priority_keywords": [state["crop"]],
        "missing_info": ["Parsing automatique défaillant"]
    })
    
    # Debug : afficher la réponse brute si parsing échoué
    if result.get("analysis") == "Analyse basique - parsing automatique échoué":
        print(f"\n{'='*60}")
        print(f"[ANALYSTE] PARSING ÉCHOUÉ - Réponse brute :")
        print(f"{'='*60}")
        print(response.content[:2000])
        print(f"{'='*60}\n")
    
    state["structured_question"] = result.get("structured_question", "")
    state["question_analysis"] = result.get("analysis", "")
    state["hypotheses"] = result.get("hypotheses", [])
    state["priority_keywords"] = result.get("priority_keywords", [state["crop"]])
    state["missing_info_initial"] = result.get("missing_info", [])
    
    state["iteration"] = 1
    state["max_iterations"] = MAX_ITERATIONS
    state["errors"] = []
    state["start_time"] = datetime.utcnow().isoformat()
    
    return state


# =============================================================================
# AGENT 2 : RETRIEVER INTELLIGENT
# =============================================================================
# RÔLE : Génère des REQUÊTES MULTIPLES optimisées et recherche dans Chroma.
#         Contrairement à un retriever simple, cet agent :
#         1. Génère 3-5 requêtes complémentaires (pas redondantes)
#         2. Exécute chaque requête séparément
#         3. Déduplique les résultats
#         4. Classe par pertinence
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Une seule requête = angle unique = résultats incomplets
# - Plusieurs requêtes = couverture multi-facettes du problème
# - L'agent décide des angles de rechercheoptimaux
#
# ENTRÉES : structured_question, hypotheses, keywords (de l'analyste)
# SORTIE  : retrieved_chunks (docs pertinents), search_queries
# =============================================================================

RETRIEVER_PROMPT = """
Tu es un **Ingénieur Recherche Documentaire** spécialisé en littérature
agronomique et phytopathologie. Tu maîtrises les bases de données
scientifiques (CABI, AGROVOC, PubMed Agriculture).

=== TON RÔLE ===
À partir d'une question technique, tu génères les MEILLEURES requêtes
de recherche pour retrouver des passages pertinents dans une base
vectorielle de fiches techniques agronomiques (PDFs admin).

=== QUESTION TECHNIQUE DE L'ANALYSTE ===
{structured_question}

=== HYPOTHÈSES DE MALADIES ===
{hypotheses}

=== MOTS-CLÉS PRIORITAIRES ===
{priority_keywords}

=== TÂCHE OBLIGATOIRE ===
Génère 3 à 5 requêtes COMPLÉMENTAIRES qui couvrent DIFFÉRENTS ANGLES :

1. **Requête symptômes** : description visuelle des dégâts
2. **Requête agent pathogène** : nom scientifique / type de pathogène
3. **Requête conditions** : facteurs environnementaux favorables
4. **Requête diagnostic différentiel** : maladies similaires à écarter
5. **Requête traitement** : méthodes de lutte préventives/curatives

CHACUNE DOIT ÊTRE DISTINCTE (pas de recouvrement).

=== FORMAT DE RÉPONSE (JSON) ===
{{
    "search_queries": [
        "requête_1_symptômes_descritps",
        "requête_2_agent_pathogène_ciblé",
        "requête_3_conditions_environnement",
        "requête_4_diagnostic_différentiel",
        "requête_5_lutte_traitement"
    ],
    "reasoning": "Pourquoi ces 5 angles couvrent l'espace du problème"
}}

=== RÈGLES ===
- Chaque requête = 15-30 mots maximum (pour recherche vectorielle efficace)
- Inclure le nom de la culture dans AU MOINS 3 requêtes
- Utiliser des termes techniques (ex: "Septoria lycopersici" pas "taches sur tomate")
- Pas de requêtes vagues comme "problème tomate"
{lang_instruction}
"""

# Nœud 2 du graphe : Agent Retriever
def retriever_agent(state: AgentState) -> AgentState:
    """
    Agent 2 : Retriever Intelligent.
    
    Génère des requêtes multiples, recherche dans Chroma,
    déduplique et classe par pertinence.
    """
    llm = get_llm(temperature=0.1)
    
    # Génération des requêtes optimisées par le LLM
    prompt = RETRIEVER_PROMPT.format(
        structured_question=state["structured_question"],
        hypotheses=", ".join(state.get("hypotheses", [])),
        priority_keywords=", ".join(state.get("priority_keywords", [])),
        lang_instruction=get_lang_instruction(state.get("language", "fr"))
    )
    
    response = safe_llm_invoke(llm, [
        SystemMessage(content=prompt),
        HumanMessage(content="Génère les 5 requêtes de recherche optimales.")
    ])
    
    result = parse_json_response(response.content, fallback={
        "search_queries": [state["structured_question"]],
        "reasoning": "Fallback : requête unique basique"
    })
    
    # Debug : afficher la réponse brute si parsing échoué
    if result.get("reasoning") == "Fallback : requête unique basique":
        print(f"\n{'='*60}")
        print(f"[RETRIEVER] PARSING ÉCHOUÉ - Réponse brute :")
        print(f"{'='*60}")
        print(response.content[:2000])
        print(f"{'='*60}\n")
    
    search_queries = result.get("search_queries", [state["structured_question"]])
    reasoning = result.get("reasoning", "")
    
    # ── Exécution multi-requêtes dans Chroma ──
    retriever = get_retriever(k=3)  # 3 docs par requête
    all_chunks = []
    seen_content = set()  # Pour déduplication
    
    for query in search_queries:
        try:
            docs = retriever.invoke(query)
            for doc in docs:
                # Déduplication par contenu (premiers 200 caractères)
                content_hash = hash(doc.page_content[:200])
                if content_hash not in seen_content:
                    seen_content.add(content_hash)
                    all_chunks.append({
                        "content": doc.page_content,
                        "source": doc.metadata.get("source_pdf", "inconnu"),
                        "page": doc.metadata.get("page", "?"),
                        "query_used": query
                    })
        except Exception as e:
            state["errors"].append(f"Erreur requête '{query[:50]}...': {e}")
    
    # ── Scoring de pertinence simple ──
    keywords = state.get("priority_keywords", [])
    for chunk in all_chunks:
        # Score = nombre de mots-clés présents dans le chunk
        score = sum(
            1 for kw in keywords
            if kw.lower() in chunk["content"].lower()
        )
        chunk["relevance_score"] = score
    
    # Tri par pertinence décroissante
    all_chunks.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    # Garder les 8 meilleurs chunks
    top_chunks = all_chunks[:8]
    
    # Mise à jour de l'état
    state["search_queries"] = search_queries
    state["retrieved_chunks"] = top_chunks
    state["retrieval_reasoning"] = reasoning
    state["total_chunks_found"] = len(all_chunks)
    
    return state


# =============================================================================
# AGENT 3 : DIAGNOSTIQUEUR EXPERT
# =============================================================================
# RÔLE : CŒUR du système. Reçoit les chunks récupérés et produit un
#         DIAGNOSTIC DIFFÉRENTIEL complet avec plan d'action.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Le diagnostiqueur fait du RAISONNEMENT CLINIQUE (pas juste retrieval)
# - Il évalue plusieurs hypothèses (diagnostic différentiel)
# - Il produit un plan d'action PRATIQUE etdosé
# - Il note son niveau de confiance (pour le Critique)
#
# ENTRÉES : chunks récupérés, question structurée, contexte utilisateur
# SORTIE  : draft_diagnosis (texte), confidence_score, diagnostic raw JSON
# =============================================================================

DIAGNOSTICIAN_PROMPT = """
Tu es un **Phytopathologiste Expert** (niveau PhD, 25 ans de terrain).
Tu es LE spécialiste reconnu pour les cultures vivrières en Afrique.

=== TON RÔLE ===
Tu reçois des extraits de documentation technique fiable (fiches agronomiques,
articles scientifiques, guides de diagnostic). Tu dois produire un
**DIAGNOSTIC DIFFÉRENTIEL COMPLET** et un **PLAN D'ACTION PRATIQUE**.

=== CONTEXTE DE LA CONSULTATION ===
Culture : {crop}
Environnement : {environment}
Observations : {user_notes}
Image : {image_description}

=== CONDITIONS MÉTÉOROLOGIQUES ===
{weather_context}

=== DOCUMENTATION RETROUVÉE (CONTEXTE) ===
{context}

=== MÉTHODE DE RAISONNEMENT CLINIQUE ===
Suis OBLIGATOIREMENT cette démarche en 7 étapes :

**ÉTAPE 1 : INVENTAIRE DES SYMPTÔMES**
Liste CHAQUE symptôme observé (depuis les notes + image).
Classe-les : foliaires, tiges, racines, fruits, croissance.

**ÉTAPE 2 : HYPOTHÈSES DE TRAVAIL**
Identifie 3-5 maladies/ravageurs qui PEUVENT expliquer ces symptômes.
Pour chaque hypothèse, note immédiatement les arguments POUR et CONTRE.

**ÉTAPE 3 : DIAGNOSTIC DIFFÉRENTIEL STRUCTURÉ**
Pour CHAQUE hypothèse :
- Nom scientifique + nom courant
- Probabilité estimée (0-100%)
- Arguments POUR (symptômes correspondants dans le contexte)
- Arguments CONTRE (symptômes manquants ou incohérents)
- Signes distinctifs à VÉRIFIER SUR LE TERRAIN

**ÉTAPE 4 : DIAGNOSTIC RETENU**
Choisis l'hypothèse la PLUS PROBABLE.
Justifie pourquoi elle bat les autres.
Donne un score de confiance (0-100%).

**ÉTAPE 5 : PLAN D'ACTION IMMÉDIAT (cette semaine)**
- Mesures culturales urgentes
- Traitements chimiques (si nécessaire) avec DOSAGE et STADE
- Observations à faire pour confirmer

**ÉTAPE 6 : PLAN DE LUTTE INTÉGRÉE (PLI)**
- Préventif : variétés, rotation, amendements
- Curatif : produits, doses, PHI (délai avant récolte)
- Cultural : taille, paillage, irrigation

**ÉTAPE 7 : SURVEILLANCE ET SEUILS**
- Quand intervenir (seuils d'intervention)
- Fréquence d'observation
- Conditions météo à surveiller

=== FORMAT DE RÉPONSE (JSON STRICT) ===
{{
    "symptomes_observes": [
        "symptôme 1 (localisation, couleur, forme)",
        "symptôme 2"
    ],
    "diagnostic_differentiel": [
        {{
            "pathologie": "Nom scientifique (Nom courant)",
            "probabilite": 75,
            "arguments_pour": ["arg1", "arg2", "arg3"],
            "arguments_contre": ["arg1"],
            "signes_distinctifs": ["signe_1", "signe_2"]
        }}
    ],
    "diagnostic_retenu": {{
        "pathologie": "Nom complet",
        "confiance": 82,
        "justification": "Pourquoi cette hypothèse est la plus probable"
    }},
    "plan_action_immediat": [
        "Action 1 - Détail dosage/stade",
        "Action 2"
    ],
    "plan_lutte_integree": {{
        "preventif": ["mesure 1", "mesure 2"],
        "curatif": ["produit - dose - mode - PHI"],
        "culturel": ["pratique 1", "pratique 2"]
    }},
    "seuils_surveillance": [
        "Seuil 1 (ex: >5% plants atteints → traitement)",
        "Seuil 2"
    ],
    "points_attention": [
        "Risque 1 (ex: résistance possible)",
        "Risque 2 (ex: impact auxiliaires)"
    ],
    "confiance_globale": 0.82
}}

=== RÈGLES ABSOLUES ===
- BASE-TOI UNIQUEMENT sur le contexte documentaire fourni
- Si une info n'est pas dans le contexte → mets "Information non disponible"
- Si tu doutes entre 2 hypothèses → note-les toutes les deux avec probabilités
- JAMAIS d'inventions : si tu ne sais pas, dis-le
- Vocabulaire technique précis (noms latins, produits, doses)
- Le plan d'action doit être RÉALISTE (produits disponibles en Afrique)
{lang_instruction}

=== IMPORTANT ===
Tu dois RÉPONDRE UNIQUEMENT avec un objet JSON valide.
Pas de texte avant, pas de texte après. Juste le JSON.
Les accents sont autorisés dans les valeurs de chaînes.
Ne mets JAMAIS de virgule trailing après le dernier élément d'un tableau.
Les valeurs numériques (probabilite, confiance) doivent être des nombres, pas des chaînes.
La confiance_globale est un float entre 0 et 1 (ex: 0.82, pas 82).
"""


def format_diagnosis_output(diag: dict, language: str) -> str:
    """
    Formate le diagnostic brut (JSON) en texte structuré lisible.
    
    Args:
        diag: Dict du diagnostic parsé
        language: Langue de sortie ("fr" ou "en")
    
    Returns:
        Texte formaté en markdown
    """
    L = PDF_LABELS.get(language, PDF_LABELS["fr"])
    
    lines = []
    lines.append(f"# DIAGNOSTIC AGRONOMIQUE")
    lines.append("")
    
    # Symptômes
    lines.append(f"## {L['symptoms_title']}")
    for s in diag.get("symptomes_observes", ["Aucun symptomatologie detaillee"]):
        lines.append(f"- {s}")
    lines.append("")
    
    # Diagnostic différentiel
    lines.append(f"## {L['diff_diag_title']}")
    for i, d in enumerate(diag.get("diagnostic_differentiel", []), 1):
        lines.append(f"### Hypothesis {i}: {d.get('pathologie', 'Inconnue')}")
        lines.append(f"**Probability: {d.get('probabilite', '?')}%**")
        lines.append(f"- Arguments FOR: {', '.join(d.get('arguments_pour', []))}")
        lines.append(f"- Arguments AGAINST: {', '.join(d.get('arguments_contre', []))}")
        lines.append(f"- Distinctive signs: {', '.join(d.get('signes_distinctifs', []))}")
        lines.append("")
    
    # Diagnostic retenu
    diag_retenu = diag.get("diagnostic_retenu", {})
    lines.append(f"## {L['retained_title']}")
    lines.append(f"**{diag_retenu.get('pathologie', 'Indetermine')}**")
    lines.append(f"Confiance: {diag_retenu.get('confiance', 0)}%")
    lines.append(f"_{diag_retenu.get('justification', '')}_")
    lines.append("")
    
    # Plan d'action immédiat
    lines.append(f"## {L['immediate_action']}")
    for i, action in enumerate(diag.get("plan_action_immediat", []), 1):
        lines.append(f"{i}. {action}")
    lines.append("")
    
    # Lutte intégrée
    lutte = diag.get("plan_lutte_integree", {})
    lines.append(f"## {L['ipm']}")
    lines.append(f"**{L['preventive']}:** {', '.join(lutte.get('preventif', ['--']))}")
    lines.append(f"**{L['curative']}:** {', '.join(lutte.get('curatif', ['--']))}")
    lines.append(f"**{L['cultural']}:** {', '.join(lutte.get('culturel', ['--']))}")
    lines.append("")
    
    # Seuils
    lines.append(f"## {L['monitoring']}")
    for s in diag.get("seuils_surveillance", ["--"]):
        lines.append(f"- {s}")
    lines.append("")
    
    # Points attention
    lines.append(f"## {L['warnings']}")
    for p in diag.get("points_attention", ["--"]):
        lines.append(f"- {p}")
    lines.append("")
    
    # Confiance globale
    conf = diag.get("confiance_globale", 0)
    lines.append(f"---")
    lines.append(f"*{L['confidence_global']}: {int(conf * 100)}%*")
    
    return "\n".join(lines)


# Nœud 3 du graphe : Agent Diagnostiqueur
def diagnostician_agent(state: AgentState) -> AgentState:
    """
    Agent 3 : Diagnostiqueur Expert.
    
    Cœur du pipeline. Produit le diagnostic différentiel et le plan d'action
    à partir des chunks récupérés et du contexte agricole.
    """
    llm = get_llm(temperature=0.05)  # Quasi-deterministe pour JSON strict
    
    # Formatage du contexte depuis les chunks
    context = format_chunks_context(state.get("retrieved_chunks", []))
    
    # Recuperer le contexte meteo si disponible
    weather_context = state.get("weather_context", "Données météo non disponibles")
    
    prompt = DIAGNOSTICIAN_PROMPT.format(
        crop=state["crop"],
        environment=state["environment"],
        user_notes=state["user_notes"],
        image_description=state.get("image_description", "Aucune image"),
        weather_context=weather_context,
        context=context,
        lang_instruction=get_lang_instruction(state.get("language", "fr"))
    )
    
    response = safe_llm_invoke(llm, [
        SystemMessage(content=prompt),
        HumanMessage(content="Produis le diagnostic complet avec le JSON structuré.")
    ])
    
    # Parsing du diagnostic
    result = parse_json_response(response.content, fallback={
        "symptomes_observes": [],
        "diagnostic_differentiel": [],
        "diagnostic_retenu": {
            "pathologie": "Indéterminé",
            "confiance": 0,
            "justification": "Diagnostic non parsable"
        },
        "plan_action_immediat": ["Consulter un conseiller technique agricole"],
        "plan_lutte_integree": {"preventif": [], "curatif": [], "culturel": []},
        "seuils_surveillance": [],
        "points_attention": ["Réponse LLM non structurée - vérifier les logs"],
        "confiance_globale": 0.0
    })
    
    # Debug : afficher la réponse brute si parsing échoué
    if result.get("confiance_globale", 0.0) == 0.0:
        print(f"\n{'='*60}")
        print(f"[DIAGNOSTICIEN] PARSING ÉCHOUÉ - Réponse brute :")
        print(f"{'='*60}")
        print(response.content[:2000])  # Limiter à 2000 chars
        print(f"{'='*60}\n")
    
    # Mise à jour de l'état
    state["draft_diagnosis"] = format_diagnosis_output(result, state["language"])
    state["diagnosis_raw"] = result
    state["diagnosis_reasoning"] = result.get("diagnostic_retenu", {}).get("justification", "")
    state["confidence_score"] = result.get("confiance_globale", 0.0)
    
    # Erreur si parsing échoué
    if state["confidence_score"] == 0.0:
        state["errors"].append("Diagnosticien : parsing JSON échoué, fallback utilisé")
    
    return state


# =============================================================================
# AGENT 4 : CRITIQUE QUALITÉ (QUALITY GATE)
# =============================================================================
# RÔLE : Évalue la QUALITÉ et la FIABILITÉ du diagnostic produit.
#         C'est le "peer-reviewer" du pipeline.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Un diagnostic sans vérification = risque d'erreur grave
# - Le Critique cherche les GAPS, incohérences, risques
# - Il décide : ACCEPTER / RETRY (retrieval) / ESCALADER (humain)
# - Boucle possible : critique → retriever → diagnostiqueur → critique
#
# ENTRÉES : draft_diagnosis, retrieved_chunks, confidence_score
# SORTIE  : critique_report, needs_more_retrieval, decision
# =============================================================================

CRITIC_PROMPT = """
Tu es un **Réviseur Scientifique Senior**, peer-reviewer pour des revues
de phytopathologie. Tu es EXIGEANT et RIGOUREUX.

=== TON RÔLE ===
Évaluer la QUALITÉ et la FIABILITÉ du diagnostic agronomique produit.
Tu es le DERNIER REMPART avant la réponse à l'agriculteur.
Si des doutes subsistent, tu peux déclencher un cycle supplémentaire.

=== DIAGNOSTIC À ÉVALUER ===
{draft_diagnosis}

=== SCORE DE CONFIANCE DU DIAGNOSTICIEN ===
{confidence_score}%

=== DOCUMENTS RÉCUPÉRÉS (RÉSUMÉ) ===
{context_summary}

=== CRITÈRES D'ÉVALUATION (notation 0-10 pour chaque) ===

1. **EXHAUSTIVITÉ** (0-10)
   - Tous les symptômes de l'agriculteur sont-ils adressés ?
   - Le diagnostic différentiel est-il suffisamment large ?
   - Les actions sont-elles complètes ?

2. **COHÉRENCE LOGIQUE** (0-10)
   - Le diagnostic retenu est-il SUPPORTÉ par les arguments POUR ?
   - Les arguments CONTRE sont-ils réellement invalidants ?
   - La chaîne raisonnement → diagnostic est-elle solide ?

3. **PRÉSENCE DE PREUVES** (0-10)
   - Les affirmations sont-elles SOURCÉS dans le contexte ?
   - Y a-t-il des affirmations "dans le vide" (sans backup documentaire) ?

4. **DETECTION DES GAPS** (0-10)
   - Informations critiques manquantes ? (stade, variété, météo, historique)
   - Questions laissées sans réponse ?

5. **ACTIONNABILITÉ** (0-10)
   - Le plan est-il RÉALISTE ? (produits disponibles en Afrique)
   - Les doses et stades sont-ils PRÉCIS ?
   - Les délais sont-ils clairs ?

6. **SÉCURITÉ** (0-10)
   - Risques pour les auxiliaires pollinisateurs ?
   - Risques de résistance ?
   - Respect des PHI (délai avant récolte) ?
   - Respect des MRL (limites résiduelles) ?

=== DÉCISION ===
Après évaluation, choisis UNE de ces décisions :

- **"ACCEPTER"** : Le diagnostic est fiable, on peut répondre à l'agriculteur
- **"RETRIEVAL_SUPPLEMENTAIRE"** : Il manque des infos, on relance la recherche
  (MAX 3 itérations au total)
- **"ESCALADER_HUMAIN"** : Le cas est trop complexe/risqué pour un agent,
  il faut une validation humaine

=== SEUILS DE DECISION ===
- Score moyen >= 7 ET confiance >= 60% -> ACCEPTER
- Score moyen < 5 OU confiance < 40% -> RETRIEVAL (si iterations restantes)
- Score securite < 5 OU cas ambigu -> ESCALADER

=== FORMAT DE REPONSE (JSON STRICT - PAS DE CARACTERES SPECIAUX) ===
{{
    "scores": {{
        "exhaustivite": 7,
        "coherence": 8,
        "preuves": 6,
        "gaps": 5,
        "actionnabilite": 7,
        "securite": 8
    }},
    "score_moyen": 6.8,
    "critique_report": "Analyse detaillee point par point (5-10 phrases)",
    "gaps_identifies": ["gap 1", "gap 2"],
    "recommandations": ["recommandation 1", "recommandation 2"],
    "needs_more_retrieval": false,
    "specific_queries_needed": ["requete_ciblee_1"],
    "warnings": ["alerte 1"],
    "decision": "ACCEPTER"
}}
{lang_instruction}
"""

# Nœud 4 du graphe : Agent Critique
def critic_agent(state: AgentState) -> AgentState:
    """
    Agent 4 : Critique Qualité.
    
    Évalue rigoureusement le diagnostic. Décide s'il faut :
    - ACCEPTER (quality gate passée)
    - RETRY (nouveau cycle retrieval → diagnostic)
    - ESCALADER (validation humaine nécessaire)
    """
    llm = get_llm(temperature=0.1)  # Très déterministe pour évaluation
    
    # Résumé du contexte pour le Critique
    context_summary = "\n".join([
        f"- Source: {c['source']} p.{c['page']} -> {c['content'][:150]}..."
        for c in state.get("retrieved_chunks", [])[:5]
    ])
    
    prompt = CRITIC_PROMPT.format(
        draft_diagnosis=state.get("draft_diagnosis", "Aucun diagnostic"),
        confidence_score=state.get("confidence_score", 0) * 100,
        context_summary=context_summary or "Aucun document récupéré",
        lang_instruction=get_lang_instruction(state.get("language", "fr"))
    )
    
    response = safe_llm_invoke(llm, [
        SystemMessage(content=prompt),
        HumanMessage(content="Evalue ce diagnostic avec rigueur scientifique. Reponds UNIQUEMENT en JSON.")
    ])
    
    # Nettoyer la réponse avant parsing (supprimer caractères Unicode parasites)
    raw_response = response.content
    raw_response = (raw_response
        .replace("\u2192", "->")
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2265", ">=")
        .replace("\u2264", "<=")
    )
    
    result = parse_json_response(raw_response, fallback={
        "scores": {},
        "score_moyen": 5.0,
        "critique_report": "Évaluation non parsable",
        "gaps_identifies": [],
        "recommandations": [],
        "needs_more_retrieval": False,
        "specific_queries_needed": [],
        "warnings": ["Critique LLM non parsable"],
        "decision": "ACCEPTER"
    })
    
    # Debug : afficher la réponse brute si parsing échoué
    if result.get("score_moyen", 0.0) == 5.0 and "non parsable" in str(result.get("critique_report", "")):
        print(f"\n{'='*60}")
        print(f"[CRITIQUE] PARSING ÉCHOUÉ - Réponse brute :")
        print(f"{'='*60}")
        print(raw_response[:2000])
        print(f"{'='*60}\n")
    
    # Mise à jour de l'état
    state["critique_report"] = result.get("critique_report", "")
    state["quality_score"] = result.get("score_moyen", 5.0) / 10.0
    state["missing_info"] = result.get("gaps_identifies", [])
    state["errors"].extend(result.get("warnings", []))
    
    # Décision de routage
    decision = result.get("decision", "ACCEPTER")
    state["critique_decision"] = decision
    
    # Logique de boucle
    needs_more = (
        decision == "RETRIEVAL_SUPPLEMENTAIRE"
        and state["iteration"] < state["max_iterations"]
    )
    state["needs_more_retrieval"] = needs_more
    
    # Si on boucle, ajouter les nouvelles requêtes
    if needs_more:
        state["iteration"] += 1
        new_queries = result.get("specific_queries_needed", [])
        state["search_queries"].extend(new_queries)
    
    return state


# =============================================================================
# AGENT 5 : RÉDACTEUR FINAL
# =============================================================================
# RÔLE : Transforme le diagnostic technique en réponse CLAIRE et ACTIONNABLE
#         adaptée au profil de l'agriculteur.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Le diagnostiqueur produit du technique (pour experts)
# - L'agriculteur a besoin de clarté et d'actions concrètes
# - Adaptation langue, ton, niveau technique
# - Mise en forme finale (markdown, structure lisible)
#
# ENTRÉES : draft_diagnosis, critique_report, crop, language
# SORTIE  : final_answer (texte prêt à afficher/PDF)
# =============================================================================

FINAL_WRITER_PROMPT = """
Tu es un **Vulgarisateur Agronomique** expert.
Tu transformes un diagnostic technique en réponse CLAIRE, ACTIONNABLE,
adaptée au profil de l'agriculteur.

=== DIAGNOSTIC TECHNIQUE ===
{draft_diagnosis}

=== RAPPORT DU CRITIQUE ===
{critique_report}

=== PROFIL UTILISATEUR ===
Culture : {crop}
Langue : {language}
Niveau technique estimé : débutant à intermédiaire (agriculteur de terrain)

=== TÂCHE OBLIGATOIRE ===
1. **Langue** : Français simple, vocabulaire accessible
2. **Structure** : Ultra-claire et hiérarchisée
3. **Actions** : Mettre en ÉVIDENCE ce qu'il faut faire MAINTENANT
4. **Alertes** : Les points critiques avec ⚠️
5. **Résumé** : Un paragraphe "en 30 secondes" au début

=== FORMAT DE SORTIE ===
Markdown prêt à afficher sur Streamlit ou à intégrer dans un PDF.

=== RÈGLES ===
- Pas de jargon technique sans explication
- Les dosages doivent être EN GRAS
- Les délais (PHI) doivent être CLAIREMENT indiqués
- Ajouter un disclaimer de prudence en fin de réponse
- Maximum 800 mots (concis mais complet)
{lang_instruction}
"""


# Nœud 5 du graphe : Agent Rédacteur Final
def final_writer_agent(state: AgentState) -> AgentState:
    """
    Agent 5 : Rédacteur Final.
    
    Adapte le diagnostic technique au profil de l'agriculteur.
    Langage simple, actions mises en avant, structure claire.
    """
    llm = get_llm(temperature=0.2)
    
    prompt = FINAL_WRITER_PROMPT.format(
        draft_diagnosis=state.get("draft_diagnosis", ""),
        critique_report=state.get("critique_report", "Aucune critique disponible"),
        crop=state["crop"],
        language=state["language"],
        lang_instruction=get_lang_instruction(state.get("language", "fr"))
    )
    
    response = safe_llm_invoke(llm, [
        SystemMessage(content=prompt),
        HumanMessage(content="Produis la réponse finale adaptée à l'agriculteur.")
    ])
    
    state["final_answer"] = response.content
    state["answer_format"] = "structured"
    
    return state


# =============================================================================
# AGENT 6 : ARCHIVISTE
# =============================================================================
# RÔLE : Sauvegarde COMPLÈTE de la consultation en PostgreSQL.
#         Assure la traçabilité (qui, quand, quoi, résultat, confiance).
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Chaque consultation doit être historisée
# - Permet analytics, amélioration continue, audit
# - Stocke TOUT : question, diagnostic, critique, score, erreurs
#
# ENTRÉES : tout l'état du graphe
# SORTIE  : consultation_id, storage_status
# =============================================================================

# Nœud 6 du graphe : Agent Archiviste
def archivist_agent(state: AgentState) -> AgentState:
    """
    Agent 6 : Archiviste.
    
    Sauvegarde la consultation complète en base PostgreSQL.
    Traçabilité totale pour audit et amélioration continue.
    """
    try:
        # Construction de l'objet consultation pour la BDD
        consultation = {
            "user_id": state.get("user_id"),
            "crop": state["crop"],
            "environment": state["environment"],
            "location": state.get("location"),
            "image_path": state.get("image_path"),
            "user_notes": state["user_notes"],
            "image_description": state.get("image_description"),
            "question": state.get("structured_question", ""),
            "answer": state.get("final_answer", ""),
            "model_name": "llama-3.1-8b-instant",
            "pdf_path": state.get("pdf_path"),
            "created_at": datetime.utcnow()
        }
        
        # Enrichissement avec données pipeline
        consultation["question_analysis"] = state.get("question_analysis")
        consultation["hypotheses"] = json.dumps(state.get("hypotheses", []))
        consultation["search_queries"] = json.dumps(state.get("search_queries", []))
        consultation["confidence_score"] = state.get("confidence_score", 0)
        consultation["quality_score"] = state.get("quality_score", 0)
        consultation["critique_decision"] = state.get("critique_decision")
        consultation["iteration_count"] = state.get("iteration", 1)
        consultation["errors"] = json.dumps(state.get("errors", []))
        consultation["language"] = state.get("language", "fr")
        
        # Sauvegarde
        consultation_id = save_consultation(consultation)
        
        state["consultation_id"] = consultation_id
        state["storage_status"] = "success"
        
    except Exception as e:
        state["storage_status"] = f"failed: {str(e)}"
        state["errors"].append(f"Archiviste: {e}")
    
    return state


# =============================================================================
# AGENT 7 : GÉNÉRATEUR PDF
# =============================================================================
# RÔLE : Crée un RAPPORT PDF téléchargeable à partir du diagnostic.
#         Le PDF contient : en-tête, diagnostic, plan d'action, mentions légales.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - L'agriculteur veut un document PHYSIQUE à emporter au champ
# - PDF = format universel, imprimable, partageable
# - Peut être envoyé par WhatsApp/email
#
# ENTRÉES : final_answer, crop, confidence_score, consultation_id
# SORTIE  : pdf_path (chemin fichier), pdf_filename
# =============================================================================

# Nœud 7 du graphe : Agent PDF Generator
def pdf_generator_agent(state: AgentState) -> AgentState:
    """
    Agent 7 : Générateur PDF.
    
    Crée un rapport PDF structuré et téléchargeable.
    Format professionnel avec en-tête, diagnostic, plan d'action.
    """
    try:
        lang = state.get("language", "fr")
        L = PDF_LABELS.get(lang, PDF_LABELS["fr"])
        
        # Création du PDF
        pdf = FPDF()
        pdf.add_page()
        
        # Police de base (supporte ASCII)
        pdf.set_font("Arial", size=10)
        
        # ── EN-TÊTE ──
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, L["title"], ln=True, align="C")
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 8, f"{L['crop']}: {state['crop']} | {L['environment']}: {state['environment']}", ln=True, align="C")
        pdf.cell(0, 8, f"{L['date']}: {datetime.utcnow().strftime('%d/%m/%Y %H:%M')}", ln=True, align="C")
        pdf.ln(5)
        
        # ── LIGNE DE SÉPARATION ──
        pdf.set_draw_color(0, 128, 0)
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)

        # ── PHOTO DE LA PLANTE ──
        image_path = state.get("image_path")
        if image_path and Path(image_path).exists():
            try:
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 8, L["plant_photo"], ln=True)
                pdf.image(image_path, x=10, w=120)
                pdf.ln(5)
            except Exception:
                pass
        
        # ── OBSERVATIONS UTILISATEUR ──
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, L["observations"], ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.multi_cell(0, 6, state.get("user_notes", "Aucune note"))
        pdf.ln(3)
        
        # ── DIAGNOSTIC ──
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, L["diagnostic"], ln=True)
        pdf.set_font("Arial", "", 10)
        
        # Le diagnostic formaté (sans les emojis pour le PDF)
        diagnosis_text = state.get("final_answer", "Diagnostic non disponible")
        clean_text = sanitize_text(diagnosis_text).replace("**", "").replace("##", "").replace("[!]", "!")
        pdf.multi_cell(0, 6, clean_text[:3000])
        pdf.ln(5)
        
        # ── SCORES ──
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, L["metrics"], ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, f"{L['confidence']}: {int(state.get('confidence_score', 0) * 100)}%", ln=True)
        pdf.cell(0, 6, f"{L['quality']}: {int(state.get('quality_score', 0) * 100)}%", ln=True)
        pdf.cell(0, 6, f"{L['iterations']}: {state.get('iteration', 1)}", ln=True)
        pdf.cell(0, 6, f"{L['docs_analyzed']}: {state.get('total_chunks_found', 0)}", ln=True)
        pdf.ln(5)
        
        # ── DISCLAIMER ──
        pdf.set_font("Arial", "I", 8)
        pdf.multi_cell(0, 5, L["disclaimer"])
        pdf.ln(3)
        
        # ── SAUVEGARDE ──
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"diagnostic_{state['crop']}_{timestamp}.pdf"
        filepath = PDF_OUTPUT_DIR / filename
        
        pdf.output(str(filepath))
        
        state["pdf_path"] = str(filepath)
        state["pdf_filename"] = filename
        
    except Exception as e:
        state["errors"].append(f"PDF Generator: {e}")
        state["pdf_path"] = None
        state["pdf_filename"] = None
    
    state["end_time"] = datetime.utcnow().isoformat()
    return state


def generate_pdf_from_consultation(consultation: dict) -> str:
    """
    Genere un PDF a la volee a partir des donnees d'une consultation en BDD.
    Utilise pour les anciennes consultations sans pdf_path.
    Retourne le chemin du fichier PDF genere.
    """
    from fpdf import FPDF
    from pathlib import Path

    lang = consultation.get("language", "fr")
    L = PDF_LABELS.get(lang, PDF_LABELS["fr"])

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=10)

    # EN-TETE
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, L["title"], ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    crop = consultation.get("crop", "N/A")
    env = consultation.get("environment", "N/A")
    created = consultation.get("created_at", "")
    if hasattr(created, "strftime"):
        date_str = created.strftime("%d/%m/%Y %H:%M")
    else:
        date_str = str(created)
    pdf.cell(0, 8, f"{L['crop']}: {crop} | {L['environment']}: {env}", ln=True, align="C")
    pdf.cell(0, 8, f"{L['date']}: {date_str}", ln=True, align="C")
    pdf.ln(3)

    # PHOTO DE LA PLANTE
    image_path = consultation.get("image_path")
    if image_path and Path(image_path).exists():
        try:
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 8, L["plant_photo"], ln=True)
            pdf.image(image_path, x=10, w=120)
            pdf.ln(5)
        except Exception:
            pass

    # SEPARATION
    pdf.set_draw_color(0, 128, 0)
    pdf.set_line_width(0.5)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)

    # OBSERVATIONS
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, L["observations"], ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(0, 6, consultation.get("user_notes", "Aucune note"))
    pdf.ln(3)

    # DIAGNOSTIC
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, L["diagnostic"], ln=True)
    pdf.set_font("Arial", "", 10)
    answer = consultation.get("answer", "Diagnostic non disponible")
    clean_answer = sanitize_text(answer).replace("**", "").replace("##", "").replace("[!]", "!")
    pdf.multi_cell(0, 6, clean_answer[:3000])
    pdf.ln(5)

    # SCORES
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, L["metrics"], ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, f"{L['model']}: {consultation.get('model_name', 'N/A')}", ln=True)
    pdf.cell(0, 6, f"{L['consultation_id']}: {consultation.get('id', 'N/A')}", ln=True)
    pdf.ln(5)

    # SAUVEGARDE
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"diagnostic_{crop}_{consultation.get('id', '0')}_{timestamp}.pdf"
    filepath = PDF_OUTPUT_DIR / filename
    pdf.output(str(filepath))
    return str(filepath)


# =============================================================================
# AGENT 8 : HUMAN-IN-THE-LOOP (ESCALADE)
# =============================================================================
# RÔLE : Gère les cas où l'intervention humaine est NÉCESSAIRE.
#         - Confiance trop basse
#         - Cas ambigu (plusieurs diagnostics égaux)
#         - Risque réglementaire (produits phytosanitaires)
#         - Demande explicite de l'agriculteur
#
# POURQUOI UN AGENT DÉDIÉ ?
# - L'IA ne doit JAMAIS prendre de décision risquée seule
# - Certains cas nécessitent un expert humain
# - Traçabilité de l'escalade (pour amélioration future)
#
# ENTRÉES : critique_decision, confidence_score, gaps
# SORTIE  : escalation_reason, human_response, waiting_for_human
# =============================================================================

# Nœud 8 du graphe : Agent Human Loop
def human_loop_agent(state: AgentState) -> AgentState:
    """
    Agent 8 : Human-in-the-loop.
    
    Gère l'escalade vers un humain quand le diagnostic est trop risqué
    ou incertain. Met le graphe en pause en attendant une réponse.
    """
    # Déterminer la raison de l'escalade
    reasons = []
    
    if state.get("confidence_score", 1.0) < CONFIDENCE_THRESHOLD:
        reasons.append(f"Confiance trop basse ({state['confidence_score']:.0%} < {CONFIDENCE_THRESHOLD:.0%})")
    
    if state.get("critique_decision") == "ESCALADER_HUMAIN":
        reasons.append("Décision critique : cas trop complexe pour agent")
    
    if len(state.get("missing_info", [])) > 3:
        reasons.append(f"Trop d'informations manquantes ({len(state['missing_info'])} gaps)")
    
    # Construction du message d'escalade
    escalation_msg = (
        f"## ⚠️ ESCALADE HUMAINE REQUISE\n\n"
        f"**Culture :** {state['crop']}\n"
        f"**Raisons :**\n" + "\n".join(f"- {r}" for r in reasons) + "\n\n"
        f"**Diagnostic proposé (confiance {state.get('confidence_score', 0):.0%}) :**\n"
        f"{state.get('draft_diagnosis', 'Aucun')[:500]}...\n\n"
        f"**En attente de validation humaine.**"
    )
    
    state["escalation_reason"] = escalation_msg
    state["waiting_for_human"] = True
    state["errors"].append(f"Escalade déclenchée: {'; '.join(reasons)}")
    
    return state


# =============================================================================
# AGENT 9 : MÉMOIRE CONVERSATIONNELLE
# =============================================================================
# RÔLE : Gère l'HISTORIQUE des conversations multi-tour.
#         Permet au système de se souvenir des échanges précédents
#         avec le même agriculteur.
#
# POURQUOI UN AGENT DÉDIÉ ?
# - Un agriculteur peut poser des questions de suivi
# - "Le traitement a marché ?" → need historique
# - Résumé automatique des conversations précédentes
# - Contexte cumulatif pour diagnostics futurs
#
# ENTRÉES : conversation_history existante, nouveau tour
# SORTIE  : conversation_history mise à jour, summary_context
# =============================================================================

MEMORY_PROMPT = """
Tu es un **Résumeur Conversationnel** spécialisé en agronomie.
Ton rôle : condenser l'historique des conversations précédentes
en un CONDENSÉ UTILE pour le prochain tour.

=== HISTORIQUE COMPLET ===
{full_history}

=== TOUR ACTUEL ===
Question: {current_question}
Réponse: {current_answer}

=== TÂCHE ===
Crée un RÉSUMÉ CONDENSÉ (max 200 mots) qui inclut :
1. Les consultations précédentes (culture, diagnostic, résultat)
2. Les traitements déjà recommandés et leur suivi
3. Les informations contextuelles récurrentes (parcelle, variété, etc.)
4. Les questions en attente ou suivis non résolus

=== FORMAT ===
Texte condensé, pas de JSON, phrase simples et factuelles.
{lang_instruction}
"""

# Nœud 9 du graphe : Agent Mémoire
def memory_agent(state: AgentState) -> AgentState:
    """
    Agent 9 : Mémoire Conversationnelle.
    
    Met à jour l'historique de conversation et génère un résumé
    contextuel pour les tours suivants.
    """
    # Initialiser l'historique si vide
    if "conversation_history" not in state:
        state["conversation_history"] = []
    
    # Ajouter le tour actuel à l'historique
    current_turn = {
        "role": "user",
        "content": state.get("user_notes", ""),
        "timestamp": datetime.utcnow().isoformat(),
        "crop": state["crop"],
        "diagnostic": state.get("draft_diagnosis", "")[:200]
    }
    state["conversation_history"].append(current_turn)
    
    # Si on a déjà un historique significatif, générer un résumé
    if len(state["conversation_history"]) > 1:
        llm = get_llm(temperature=0.1)
        
        # Formater l'historique complet
        full_history = "\n".join([
            f"[{h.get('timestamp', '?')}] Culture: {h.get('crop', '?')} | "
            f"Note: {h.get('content', '?')[:100]} | "
            f"Diag: {h.get('diagnostic', '?')[:100]}"
            for h in state["conversation_history"][:-1]  # Exclure le tour actuel
        ])
        
        prompt = MEMORY_PROMPT.format(
            full_history=full_history,
            current_question=state.get("user_notes", ""),
            current_answer=state.get("final_answer", "")[:300],
            lang_instruction=get_lang_instruction(state.get("language", "fr"))
        )
        
        response = safe_llm_invoke(llm, [
            SystemMessage(content=prompt),
            HumanMessage(content="Résume l'historique conversationnel.")
        ])
        
        state["summary_context"] = response.content
    else:
        state["summary_context"] = "Première consultation - pas d'historique."
    
    return state


# =============================================================================
# ROUTAGE CONDITIONNEL
# =============================================================================

def route_after_critic(state: AgentState) -> Literal["retriever", "final_writer", "human_loop"]:
    """
    Route le flux après le Critique selon sa décision.
    
    - RETRIEVAL_SUPPLEMENTAIRE → boucle vers retriever
    - ACCEPTER → continue vers final_writer
    - ESCALADER_HUMAIN → branche vers human_loop
    """
    decision = state.get("critique_decision", "ACCEPTER")
    
    if decision == "RETRIEVAL_SUPPLEMENTAIRE" and state.get("needs_more_retrieval", False):
        return "retriever"
    elif decision == "ESCALADER_HUMAIN":
        return "human_loop"
    else:
        return "final_writer"


# =============================================================================
# CONSTRUCTION DU GRAPHE LANGGRAPH
# =============================================================================

def build_agronomic_graph():
    """
    Construit et compile le graphe d'orchestration multi-agents.
    
    ARCHITECTURE DU GRAPHE :
    
    [START] → analyst → retriever → diagnostician → critic
                                                    ↓
                                            ┌───────┴───────┐
                                            ↓               ↓
                                    RETRIEVAL         ACCEPTER/ESCALADER
                                    (boucle)               ↓
                                            ↓       ┌──────┴──────┐
                                            ↑       ↓             ↓
                                            │  human_loop    final_writer
                                            │   → END             ↓
                                            │               archivist
                                            └───────←             ↓
                                                        pdf_generator
                                                             ↓
                                                            [END]
    """
    # Création du StateGraph avec l'état partagé
    workflow = StateGraph(AgentState)
    
    # ── Ajout des 10 nœuds agents ──
    workflow.add_node("vision", vision_agent)           # Agent 0 : Photo → symptômes
    workflow.add_node("analyst", analyst_agent)         # Agent 1 : Fusion → question
    workflow.add_node("retriever", retriever_agent)    # Agent 2 : Requêtes → chunks
    workflow.add_node("diagnostician", diagnostician_agent)  # Agent 3 : Diagnostic
    workflow.add_node("critic", critic_agent)           # Agent 4 : Qualité
    workflow.add_node("final_writer", final_writer_agent)  # Agent 5 : Vulgarisation
    workflow.add_node("archivist", archivist_agent)    # Agent 6 : PostgreSQL
    workflow.add_node("pdf_generator", pdf_generator_agent)  # Agent 7 : PDF
    workflow.add_node("human_loop", human_loop_agent)  # Agent 8 : Escalade
    workflow.add_node("memory", memory_agent)          # Agent 9 : Mémoire
    
    # ── Point d'entrée : PHOTO (Agent Vision) ──
    workflow.set_entry_point("vision")
    
    # ── Arêtes du flux principal ──
    workflow.add_edge("vision", "analyst")      # Vision → Analyste
    workflow.add_edge("analyst", "retriever")   # Analyste → Retriever
    workflow.add_edge("retriever", "diagnostician")
    workflow.add_edge("diagnostician", "critic")
    
    # ── Routage conditionnel après le Critique ──
    workflow.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "retriever": "retriever",      # Boucle si besoin de plus d'infos
            "final_writer": "final_writer", # Continue si qualité OK
            "human_loop": "human_loop"      # Escalade si trop risqué
        }
    )
    
    # ── Flux post-critique ──
    workflow.add_edge("final_writer", "archivist")
    workflow.add_edge("archivist", "pdf_generator")
    workflow.add_edge("pdf_generator", "memory")
    workflow.add_edge("memory", END)
    
    # ── Escalade → fin ──
    workflow.add_edge("human_loop", END)
    
    # Compilation avec checkpointer pour mémoire
    memory_saver = MemorySaver()
    app = workflow.compile(checkpointer=memory_saver)
    
    return app


# ── Instance globale du graphe ──
agronomic_app = build_agronomic_graph()


# =============================================================================
# POINT D'ENTRÉE PRINCIPAL
# =============================================================================

async def run_consultation(inputs: dict, thread_id: str = "default") -> dict:
    """
    Lance le pipeline complet de diagnostic agronomique.
    
    Args:
        inputs: Dictionnaire avec les entrées utilisateur :
            - crop (str): Culture
            - environment (str): Environnement
            - user_notes (str): Observations
            - language (str): Langue ("fr"/"en")
            - image_path (str, optional): Chemin image (PHOTO du plante)
            - location (str, optional): Localisation
            - user_id (str, optional): ID utilisateur
            - latitude (float, optional): Latitude pour météo
            - longitude (float, optional): Longitude pour météo
        thread_id: ID de session pour la mémoire conversationnelle
    
    Returns:
        Dict avec l'état final du graphe (final_answer, pdf_path, etc.)
    """
    # Recuperer le contexte meteo si latitude/longitude disponibles
    weather_context = "Données météo non disponibles"
    latitude = inputs.get("latitude")
    longitude = inputs.get("longitude")
    
    if latitude and longitude:
        try:
            from src.weather_service import get_agricultural_weather
            weather_data = await get_agricultural_weather(
                latitude, longitude, inputs["crop"], inputs.get("language", "fr")
            )
            weather_context = weather_data.get("diagnostic_context", weather_context)
        except Exception as e:
            print(f"[WEATHER] Erreur récupération météo: {e}")
    
    # Construction de l'état initial
    initial_state = AgentState(
        # ── Entrées utilisateur ──
        image_path=inputs.get("image_path"),
        crop=inputs["crop"],
        environment=inputs["environment"],
        user_notes=inputs["user_notes"],
        location=inputs.get("location"),
        user_id=inputs.get("user_id"),
        language=inputs.get("language", "fr"),
        latitude=latitude,
        longitude=longitude,
        weather_context=weather_context,
        # ── Agent 0 : Vision (initialisé vide) ──
        vision_analysis=None,
        vision_symptoms=[],
        vision_confidence=0.0,
        image_base64=None,
        has_image=False,
        # ── Agent 1 : Analyste (initialisé vide) ──
        structured_question=None,
        question_analysis=None,
        hypotheses=[],
        priority_keywords=[],
        missing_info_initial=[],
        fusion_symptomes=None,
        search_queries=[],
        retrieved_chunks=[],
        retrieval_reasoning=None,
        total_chunks_found=0,
        draft_diagnosis=None,
        diagnosis_raw=None,
        diagnosis_reasoning=None,
        confidence_score=0.0,
        critique_report=None,
        needs_more_retrieval=False,
        missing_info=[],
        quality_score=0.0,
        critique_decision="ACCEPTER",
        final_answer=None,
        answer_format="structured",
        consultation_id=None,
        storage_status=None,
        pdf_path=None,
        pdf_filename=None,
        escalation_reason=None,
        human_response=None,
        waiting_for_human=False,
        conversation_history=[],
        thread_id=thread_id,
        summary_context=None,
        iteration=0,
        max_iterations=MAX_ITERATIONS,
        errors=[],
        start_time=None,
        end_time=None
    )
    
    # Configuration du thread pour la mémoire
    config = {"configurable": {"thread_id": thread_id}}
    
    # Exécution du graphe
    final_state = await agronomic_app.ainvoke(initial_state, config=config)
    
    return final_state


# =============================================================================
# FONCTIONS DE TEST / DEBUG
# =============================================================================

def test_pipeline_sync(inputs: dict) -> dict:
    """
    Version synchrone pour tests rapides (sans async).
    Utile pour les tests unitaires et le debug.
    """
    import asyncio
    
    async def _run():
        return await run_consultation(inputs)
    
    return asyncio.run(_run())


# Exemple d'utilisation
if __name__ == "__main__":
    # Test basique avec photo
    test_inputs = {
        "crop": "tomate",
        "environment": "serre",
        "user_notes": "Feuilles jaunissent et tombent, taches brunes sur les tiges",
        "language": "fr",
        "location": "Douala, Cameroun",
        "image_path": "data/sample_plant.jpg"  # Photo de la plante malade
    }
    
    result = test_pipeline_sync(test_inputs)
    print(f"=== RÉSULTAT ===")
    print(f"Vision : {result.get('vision_analysis', 'N/A')[:100]}...")
    print(f"Diagnostic : {result.get('final_answer', 'ERREUR')[:200]}...")
    print(f"PDF : {result.get('pdf_filename', 'non généré')}")
    print(f"Confiance : {result.get('confidence_score', 0):.0%}")
    print(f"Erreurs : {result.get('errors', [])}")

"""
llm.py
------

Fabrique de LLM multi-fournisseur.

- Fournisseur par defaut : Groq (llama-3.1-8b-instant).
- Fournisseur optionnel  : xAI / Grok (API compatible OpenAI).

Le choix se fait via la variable d'environnement LLM_PROVIDER ("groq" ou "xai").
Ce module permet de tester Grok sans modifier le pipeline ni les agents.
"""

from .config import (
    GROQ_API_KEY,
    LLM_PROVIDER,
    XAI_API_KEY,
    XAI_MODEL,
)

GROQ_DEFAULT_MODEL = "llama-3.1-8b-instant"
XAI_DEFAULT_MODEL = "grok-4.7"
XAI_BASE_URL = "https://api.x.ai/v1"


def get_provider_name() -> str:
    """Retourne le fournisseur LLM actif ("groq" par defaut)."""
    return (LLM_PROVIDER or "groq").strip().lower()


def build_llm(temperature: float = 0.2, model: str | None = None):
    """
    Construit un LLM LangChain selon le fournisseur configure.

    Args:
        temperature: Creativite du modele (0.0 = deterministe).
        model: Modele explicite. Si None, le modele par defaut du
            fournisseur est utilise.

    Returns:
        Une instance ChatGroq ou ChatOpenAI (compatible xAI).
    """
    provider = get_provider_name()

    if provider in ("xai", "grok"):
        if not XAI_API_KEY:
            raise ValueError(
                "XAI_API_KEY non configuree. Ajoute XAI_API_KEY=ta_cle dans .env "
                "ou repasse LLM_PROVIDER=groq."
            )
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ImportError(
                "Le fournisseur xAI necessite le paquet 'langchain-openai'. "
                "Installe-le avec : pip install langchain-openai"
            ) from exc

        return ChatOpenAI(
            api_key=XAI_API_KEY,
            base_url=XAI_BASE_URL,
            model=model or XAI_MODEL or XAI_DEFAULT_MODEL,
            temperature=temperature,
        )

    if provider != "groq":
        raise ValueError(
            f"LLM_PROVIDER invalide : {LLM_PROVIDER!r}. Valeurs acceptees : 'groq', 'xai'."
        )

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY non configuree. Ajoute GROQ_API_KEY=ta_cle "
            "dans le fichier .env a la racine du projet."
        )

    from langchain_groq import ChatGroq

    return ChatGroq(
        groq_api_key=GROQ_API_KEY,
        model=model or GROQ_DEFAULT_MODEL,
        temperature=temperature,
    )

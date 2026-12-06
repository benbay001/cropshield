# CropShield — Docteur Agricole

Diagnostic agronomique assisté par IA pour l'Afrique. L'utilisateur photographie
une plante, décrit ses observations (texte ou voix), et reçoit un diagnostic
structuré, des recommandations de traitement et un rapport PDF — avec escalade
vers un expert humain lorsque la confiance est insuffisante.

## Fonctionnalités

- **Diagnostic multi-agents** : un graphe LangGraph de 10 agents (vision, analyse,
  retrieval RAG, diagnostic, critique, rédaction, archivage, PDF, escalade humaine,
  mémoire).
- **Photo + texte + voix** : analyse d'image, notes libres, transcription audio
  multilingue (Groq Whisper, 23 langues proposées).
- **RAG ancré sur documents** : base vectorielle Chroma alimentée par des PDF
  agronomiques de référence.
- **Rapport PDF** téléchargeable pour chaque consultation.
- **Historique** filtrable et recherche.
- **Météo agricole** 7 jours, alertes et conseils par culture (Open-Meteo).
- **Rôles** : utilisateur, chef d'antenne, administrateur (gestion des utilisateurs,
  statistiques, ingestion documentaire).
- **Fournisseur LLM configurable** : Groq par défaut, Grok (xAI) en option via
  `LLM_PROVIDER=xai` (API compatible OpenAI).
- **Web + Android** (React + Capacitor).

## Architecture

```
frontend/ (React + Vite + Capacitor)
        │  REST
        ▼
src/api.py (FastAPI)
        │
        ▼
src/rag_graph.py (LangGraph, 10 agents)
        ├── Groq (LLM + Whisper)
        ├── Chroma (RAG, data/chroma)
        ├── PostgreSQL (utilisateurs, consultations)
        └── Open-Meteo / Nominatim (météo, géocodage)
```

### Agents du graphe

| # | Agent | Rôle |
|---|-------|------|
| 0 | Vision | Photo → symptômes visuels |
| 1 | Analyste | Fusion symptômes + notes → question technique |
| 2 | Retriever | Requêtes → chunks pertinents (Chroma) |
| 3 | Diagnostiqueur | Diagnostic différentiel + plan d'action |
| 4 | Critique | Score qualité → accepter / relancer / escalader |
| 5 | Rédacteur | Vulgarisation de la réponse |
| 6 | Archiviste | Sauvegarde PostgreSQL |
| 7 | Générateur PDF | Rapport téléchargeable |
| 8 | Escalade humaine | Si confiance < seuil |
| 9 | Mémoire | Historique conversationnel |

## Stack

- **Backend** : Python 3.12, FastAPI, LangChain, LangGraph, ChromaDB, PostgreSQL
- **LLM / audio** : Groq (`llama-3.1-8b-instant`, `whisper-large-v3`)
- **Frontend** : React 19, Vite 5, React Router 7, Axios, lucide-react
- **Mobile** : Capacitor 8 (Android)
- **Météo** : Open-Meteo, Nominatim (sans clé API)

## Structure du projet

```
src/                 Backend FastAPI + pipeline RAG
  api.py             API REST
  rag_graph.py       Graphe multi-agents LangGraph
  rag_store.py       Accès Chroma
  ingestion_admin.py Ingestion des PDF dans Chroma
  db.py              Accès PostgreSQL
  weather_service.py Météo et géocodage
  config.py          Chemins et variables d'environnement
frontend/            Application React + Capacitor
  src/pages/         Diagnostic, Historique, Météo, Réglages, Admin, Chef d'antenne
  android/           Projet natif Capacitor
sql/schema.sql       Schéma PostgreSQL
data/                Données runtime (ignoré par Git)
```

## Installation

### Prérequis

- Python 3.12+
- Node.js 20+
- PostgreSQL 14+

### 1. Backend

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configuration

```bash
cp .env.example .env
```

Renseigner au minimum `GROQ_API_KEY`. Les identifiants PostgreSQL se configurent
dans `src/db.py` (variables à extraire dans un module de config pour la production).

### 3. Base de données

```bash
createdb agri_agent_rag
psql -d agri_agent_rag -f sql/schema.sql
```

### 4. Base vectorielle (RAG)

Placer les PDF agronomiques dans `data/pdfs_admin/`, puis :

```bash
python -m src.ingestion_admin
```

### 5. Lancer le backend

```bash
python -m uvicorn src.api:app --host 0.0.0.0 --port 8001
```

Documentation interactive : http://localhost:8001/docs

### 6. Lancer le frontend

```bash
cd frontend
npm install
npm run dev
```

Ouvrir http://localhost:5175

### 7. Build mobile Android (optionnel)

```bash
cd frontend
npm run build
npx cap sync android
npx cap open android
```

## Configuration

| Variable | Description | Défaut |
|----------|-------------|--------|
| `GROQ_API_KEY` | Clé API Groq (LLM + Whisper) | — |
| `LLM_PROVIDER` | Fournisseur LLM : `groq` ou `xai` | `groq` |
| `XAI_API_KEY` | Clé API xAI (si `LLM_PROVIDER=xai`) | — |
| `XAI_MODEL` | Modèle Grok utilisé | `grok-4.7` |
| `CHROMA_DIR` | Dossier de persistance Chroma | `data/chroma` |
| `ADMIN_PDFS_DIR` | Dossier des PDF de référence | `data/pdfs_admin` |

### Activer Grok (xAI)

Le pipeline utilise Groq par défaut. Pour exécuter les agents de texte sur
Grok, installe le client compatible OpenAI et configure le `.env` :

```bash
pip install langchain-openai
```

```env
LLM_PROVIDER=xai
XAI_API_KEY=ta_cle_xai
XAI_MODEL=grok-4.7
```

L'API xAI est compatible OpenAI (`https://api.x.ai/v1`). L'agent vision
utilise encore un modèle Groq. Le fournisseur est sélectionné dans
`src/llm.py`, sans modifier les agents.

## API (aperçu)

| Méthode | Route | Description |
|---------|-------|-------------|
| POST | `/api/auth/login` | Connexion |
| POST | `/api/auth/register` | Inscription |
| POST | `/api/diagnostic` | Diagnostic avec image |
| POST | `/api/diagnostic/text` | Diagnostic texte |
| GET | `/api/consultations` | Historique |
| GET | `/api/consultations/{id}/pdf` | Rapport PDF |
| GET/POST | `/api/weather/*` | Météo, alertes, géocodage |
| GET/POST | `/api/admin/*` | Administration |
| POST | `/api/speech-to-text` | Transcription audio |

## Statut et limites connues

- L'authentification et le contrôle d'accès côté serveur doivent être renforcés
  (JWT, RBAC, restriction CORS) avant toute mise en production.
- La couverture du corpus RAG dépend des PDF fournis (actuellement tomate).
- La mémoire conversationnelle est en RAM et n'est pas persistante entre redémarrages.
- L'escalade humaine produit un message mais n'a pas encore de file de tickets.
- Avec `LLM_PROVIDER=xai`, l'agent vision continue d'utiliser un modèle Groq.

## Feuille de route

- Authentification JWT + RBAC et isolation multi-tenant.
- Parcelles, campagnes et journal de culture.
- Module finances (dépenses, revenus, rentabilité).
- Mode hors-ligne et synchronisation.
- Escalade agronome actionnable et notifications.
- Marketplace et canaux WhatsApp/SMS.
- Abstraction complète du fournisseur LLM (y compris l'agent vision).

## Licence

MIT — voir [LICENSE](LICENSE).

"""
app_streamlit.py
================
Interface graphique Docteur Agricole - Style Airbnb Responsive
Login/Inscription - Diagnostic - Historique - Parametres - Admin
"""
import streamlit as st
import asyncio
import sys
import streamlit.components.v1 as components
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag_graph import run_consultation, sanitize_text, generate_pdf_from_consultation
from src.config import DATA_DIR, CHROMA_DIR, PDFS_ADMIN_DIR

# =============================================================================
# CONFIGURATION PAGE
# =============================================================================
st.set_page_config(
    page_title="Docteur Agricole",
    page_icon="\U0001f33f",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =============================================================================
# CSS CUSTOM - DESIGN MOBILE APP TEAL / JAUNE / BLANC
# =============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');
    * { font-family: 'Poppins', sans-serif; }

    /* Fond principal */
    .stApp {
        background: #e0f2f1 !important;
    }

    /* ── HEADER PRINCIPAL ── */
    .main-header {
        background: linear-gradient(135deg, #00897b 0%, #00695c 50%, #004d40 100%);
        padding: 2.5rem 2rem;
        border-radius: 0 0 30px 30px;
        color: white;
        margin: -1rem -1rem 2rem -1rem;
        text-align: center;
        box-shadow: 0 8px 30px rgba(0,77,64,0.3);
        position: relative;
        overflow: hidden;
    }
    .main-header::before {
        content: '';
        position: absolute;
        top: -50%;
        right: -30%;
        width: 300px;
        height: 300px;
        background: rgba(255,255,255,0.05);
        border-radius: 50%;
    }
    .main-header::after {
        content: '';
        position: absolute;
        bottom: -40%;
        left: -20%;
        width: 250px;
        height: 250px;
        background: rgba(255,213,79,0.08);
        border-radius: 50%;
    }
    .main-header h1 {
        font-size: 1.8rem;
        font-weight: 800;
        margin: 0;
        text-shadow: 0 2px 4px rgba(0,0,0,0.2);
        position: relative;
        z-index: 1;
    }
    .main-header p {
        font-size: 0.9rem;
        opacity: 0.9;
        margin-top: 0.5rem;
        position: relative;
        z-index: 1;
    }

    /* ── CARDS ── */
    .card {
        background: white;
        border-radius: 20px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        border: none;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
    }
    .card-title {
        font-size: 1rem;
        font-weight: 700;
        color: #00695c;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* ── TAGS / BADGES ── */
    .tag {
        display: inline-block;
        background: #e0f2f1;
        color: #00695c;
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        margin: 3px;
        border: 1px solid #b2dfdb;
    }
    .tag-warning { background: #fff8e1; color: #f57f17; border-color: #ffe082; }
    .tag-danger { background: #fce4ec; color: #c62828; border-color: #ef9a9a; }
    .tag-info { background: #e3f2fd; color: #1565c0; border-color: #90caf9; }

    /* ── SCORE BAR ── */
    .score-bar {
        background: #e0e0e0;
        border-radius: 10px;
        height: 8px;
        overflow: hidden;
        margin: 8px 0;
    }
    .score-fill {
        height: 100%;
        border-radius: 10px;
        transition: width 1s ease;
    }
    .score-high { background: linear-gradient(90deg, #66bb6a, #00897b); }
    .score-medium { background: linear-gradient(90deg, #ffd54f, #ff8f00); }
    .score-low { background: linear-gradient(90deg, #ef5350, #c62828); }

    /* ── BOUTONS PRINCIPAUX (TEAL) - Pleine largeur ── */
    .stButton > button {
        background: linear-gradient(135deg, #00897b, #00695c) !important;
        color: white !important;
        border: none !important;
        border-radius: 50px !important;
        padding: 0.85rem 0 !important;
        width: 100% !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        letter-spacing: 0.5px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 6px 20px rgba(0,105,92,0.35) !important;
        min-height: 52px !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(0,105,92,0.45) !important;
        background: linear-gradient(135deg, #00796b, #004d40) !important;
    }
    .stButton > button span,
    .stButton > button p,
    .stButton > button div {
        color: white !important;
    }

    /* ── BOUTONS TELECHARGER (JAUNE) - Pleine largeur diagnostic ── */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #ffd54f, #ffb300) !important;
        color: #004d40 !important;
        border: none !important;
        border-radius: 50px !important;
        padding: 0.85rem 0 !important;
        width: 100% !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        letter-spacing: 0.3px !important;
        box-shadow: 0 6px 20px rgba(255,179,0,0.35) !important;
        transition: all 0.3s ease !important;
        min-height: 52px !important;
    }
    .stDownloadButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(255,179,0,0.45) !important;
    }
    .stDownloadButton > button span,
    .stDownloadButton > button p,
    .stDownloadButton > button div {
        color: #004d40 !important;
        font-weight: 700 !important;
    }

    /* ── BOUTON TELECHARGER PETIT (Historique, juste fleche) ── */
    [data-testid="stExpander"] .stDownloadButton > button {
        background: linear-gradient(135deg, #00897b, #00695c) !important;
        color: white !important;
        width: auto !important;
        min-height: 40px !important;
        padding: 0.4rem 1.2rem !important;
        border-radius: 12px !important;
        font-size: 1.3rem !important;
        box-shadow: 0 3px 10px rgba(0,105,92,0.3) !important;
    }
    [data-testid="stExpander"] .stDownloadButton > button:hover {
        background: linear-gradient(135deg, #00796b, #004d40) !important;
        transform: translateY(-1px) !important;
    }
    [data-testid="stExpander"] .stDownloadButton > button span,
    [data-testid="stExpander"] .stDownloadButton > button p,
    [data-testid="stExpander"] .stDownloadButton > button div {
        color: white !important;
    }

    /* ── INPUTS ── */
    .stSelectbox > div > div,
    .stTextArea > div > div > textarea,
    .stTextInput > div > div > input {
        border-radius: 14px !important;
        border: 2px solid #b2dfdb !important;
        padding: 0.6rem 1rem !important;
        background: white !important;
        color: #004d40 !important;
    }
    .stSelectbox > div > div:focus-within,
    .stTextArea > div > div > textarea:focus-within,
    .stTextInput > div > div > input:focus-within {
        border-color: #00897b !important;
        box-shadow: 0 0 0 3px rgba(0,137,123,0.15) !important;
    }

    /* ── OPTIONS DEROULANTES (Selectbox) ── */
    [data-baseweb="select"] {
        background: white !important;
    }
    [data-baseweb="select"] span,
    [data-baseweb="select"] div {
        color: #004d40 !important;
    }
    [role="listbox"] {
        background: white !important;
        border: 2px solid #b2dfdb !important;
        border-radius: 12px !important;
    }
    [role="option"] {
        color: #004d40 !important;
        background: white !important;
        padding: 10px 14px !important;
    }
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {
        background: #e0f2f1 !important;
        color: #004d40 !important;
    }
    [role="option"] span,
    [role="option"] div {
        color: #004d40 !important;
    }
    [data-baseweb="popover"] [role="listbox"] li {
        color: #004d40 !important;
        background: white !important;
    }
    [data-baseweb="popover"] [role="listbox"] li:hover {
        background: #e0f2f1 !important;
    }

    /* ── BOUTONS FORMULAIRE (Se connecter, Creer compte, etc.) ── */
    .stFormSubmitButton > button,
    [data-testid="stFormSubmitForm"] button {
        background: linear-gradient(135deg, #00897b, #00695c) !important;
        color: white !important;
        border: none !important;
        border-radius: 50px !important;
        padding: 0.85rem 0 !important;
        width: 100% !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        min-height: 52px !important;
        box-shadow: 0 6px 20px rgba(0,105,92,0.35) !important;
        transition: all 0.3s ease !important;
    }
    .stFormSubmitButton > button:hover,
    [data-testid="stFormSubmitForm"] button:hover {
        background: linear-gradient(135deg, #00796b, #004d40) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(0,105,92,0.45) !important;
    }
    .stFormSubmitButton > button span,
    .stFormSubmitButton > button p,
    .stFormSubmitButton > button div,
    [data-testid="stFormSubmitForm"] button span,
    [data-testid="stFormSubmitForm"] button p,
    [data-testid="stFormSubmitForm"] button div {
        color: white !important;
    }

    /* ── BOUTON SIDEBAR (hamburger) ── */
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebar"] button,
    header[data-testid="stHeader"] button {
        background: #00897b !important;
        color: white !important;
        border-radius: 10px !important;
        width: 40px !important;
        height: 40px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    [data-testid="stSidebarCollapseButton"] svg,
    [data-testid="stSidebar"] button svg,
    header[data-testid="stHeader"] button svg {
        color: white !important;
        fill: white !important;
        stroke: white !important;
    }
    [data-testid="stSidebarCollapseButton"]:hover,
    header[data-testid="stHeader"] button:hover {
        background: #004d40 !important;
    }

    /* ── MENU TROIS POINTS (header droit) ── */
    #MainMenu {
        visibility: visible !important;
        opacity: 1 !important;
    }
    #MainMenu > button {
        background: #00897b !important;
        color: white !important;
        border-radius: 10px !important;
        width: 40px !important;
        height: 40px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15) !important;
    }
    #MainMenu > button:hover {
        background: #004d40 !important;
    }
    #MainMenu > button svg {
        color: white !important;
        fill: white !important;
        stroke: white !important;
    }
    /* Menu deroulant du bouton trois points */
    #MainMenu [data-testid="stMainMenuDropdown"],
    #MainMenu ul,
    #MainMenu div[role="menu"] {
        background: white !important;
        border: 1px solid #b2dfdb !important;
        border-radius: 12px !important;
        box-shadow: 0 6px 20px rgba(0,0,0,0.12) !important;
    }
    #MainMenu [data-testid="stMainMenuDropdown"] button,
    #MainMenu ul li,
    #MainMenu div[role="menu"] button,
    #MainMenu div[role="menu"] div {
        color: #004d40 !important;
        background: white !important;
    }
    #MainMenu [data-testid="stMainMenuDropdown"] button:hover,
    #MainMenu ul li:hover,
    #MainMenu div[role="menu"] button:hover,
    #MainMenu div[role="menu"] div:hover {
        background: #e0f2f1 !important;
        color: #004d40 !important;
    }
    #MainMenu [data-testid="stMainMenuDropdown"] span,
    #MainMenu ul li span,
    #MainMenu div[role="menu"] span {
        color: #004d40 !important;
    }

    /* ── FILE UPLOADER - masquer texte, garder icone ── */
    [data-testid="stFileUploader"] label,
    [data-testid="stFileUploader"] small,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] div > div > span,
    [data-testid="stFileUploader"] p {
        color: #004d40 !important;
    }
    [data-testid="stFileUploaderDropzone"] {
        background: white !important;
        border: 2px dashed #00897b !important;
        border-radius: 14px !important;
        min-height: 60px !important;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #004d40 !important;
        background: #e0f2f1 !important;
    }
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] p,
    [data-testid="stFileUploaderDropzone"] div {
        color: #004d40 !important;
    }
    /* Masquer le texte "Browse files" et "200MB per file" */
    [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] {
        background: linear-gradient(135deg, #00897b, #00695c) !important;
        color: white !important;
        border-radius: 12px !important;
        border: none !important;
        font-weight: 600 !important;
    }
    [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] span,
    [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] p,
    [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"] div {
        color: white !important;
    }

    /* ── TOUS LES LABELS / TEXTES ── */
    label, .stMarkdown, .stMarkdown p, .stMarkdown span,
    [data-testid="stWidgetLabel"],
    .stSelectbox label, .stTextArea label, .stTextInput label,
    .stFileUploader label, .stCameraInput label,
    .stRadio label, .stSlider label,
    .stTabs [data-baseweb="tab"],
    h1, h2, h3, h4, h5, h6,
    p, span, div {
        color: #1a1a1a !important;
    }

    /* Labels Streamlit */
    [data-baseweb="select"] ~ label,
    [data-baseweb="input"] ~ label,
    [data-baseweb="textarea"] ~ label,
    .stSelectbox > div > label,
    .stTextArea > div > label,
    .stTextInput > div > label,
    .stFileUploader > div > label,
    .stSlider > div > label {
        color: #004d40 !important;
        font-weight: 600 !important;
    }

    small, .stCaption, [data-testid="stCaptionContainer"] {
        color: #555 !important;
    }

    .stTextInput > div > div > input::placeholder,
    .stTextArea > div > div > textarea::placeholder {
        color: #888 !important;
    }

    /* Radio buttons text */
    .stRadio > div > div > label,
    .stRadio > div > div > div > label {
        color: #004d40 !important;
    }
    .stRadio > div > div > label span,
    .stRadio > div > div > div > label span {
        color: #004d40 !important;
    }

    /* ── SIDEBAR ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #004d40 0%, #00695c 50%, #00897b 100%) !important;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: white !important;
    }
    section[data-testid="stSidebar"] .stRadio > div {
        color: white !important;
    }
    section[data-testid="stSidebar"] hr {
        border-color: rgba(255,255,255,0.2) !important;
    }

    /* ── TABS ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: #e0f2f1;
        border-radius: 14px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 12px;
        padding: 10px 20px;
        font-weight: 600;
        color: #00695c;
    }
    .stTabs [aria-selected="true"] {
        background: white !important;
        color: #00695c !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
    }

    /* ── METRICS ── */
    [data-testid="stMetric"] {
        background: white;
        border-radius: 16px;
        padding: 1rem;
        box-shadow: 0 3px 12px rgba(0,0,0,0.06);
        border-left: 4px solid #00897b;
    }
    [data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #00695c !important;
        font-weight: 700 !important;
    }

    /* ── EXPANDERS ── */
    .streamlit-expanderHeader,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary div {
        color: #004d40 !important;
        font-weight: 600 !important;
        background: #e0f2f1 !important;
        border-radius: 14px !important;
        border: 2px solid #b2dfdb !important;
    }
    [data-testid="stExpander"] summary:hover {
        background: #b2dfdb !important;
        border-color: #00897b !important;
    }
    [data-testid="stExpander"] {
        border: none !important;
        margin-bottom: 0.8rem !important;
    }

    hr { border: none; border-top: 2px solid #e0f2f1; margin: 1.5rem 0; }

    /* ── USER BADGE ── */
    .user-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(255,255,255,0.15);
        padding: 8px 16px;
        border-radius: 20px;
        font-size: 0.85rem;
        color: white;
        backdrop-filter: blur(4px);
        border: 1px solid rgba(255,255,255,0.2);
    }

    /* ── SECTION TITLES ── */
    .section-title {
        font-size: 0.85rem;
        font-weight: 700;
        color: #00897b;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.5rem;
    }

    /* ── LOGIN BOX ── */
    .login-box {
        max-width: 420px;
        margin: 2rem auto;
        background: white;
        border-radius: 24px;
        padding: 2.5rem;
        box-shadow: 0 12px 40px rgba(0,77,64,0.15);
    }

    /* ── MOBILE ── */
    @media (max-width: 768px) {
        .main-header { padding: 1.5rem; margin: -1rem -0.5rem 1.5rem -0.5rem; }
        .main-header h1 { font-size: 1.4rem; }
        .card { padding: 1.2rem; border-radius: 16px; }
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# SESSION STATE INIT
# =============================================================================
def init_session():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "page" not in st.session_state:
        st.session_state.page = "login"
    if "session_restored" not in st.session_state:
        st.session_state.session_restored = False

init_session()


def save_session_to_storage(user_data):
    """Sauvegarde la session dans un fichier JSON."""
    import json
    session_file = DATA_DIR / ".session.json"
    with open(session_file, "w") as f:
        json.dump(user_data, f)


def clear_session_from_storage():
    """Supprime le fichier de session."""
    session_file = DATA_DIR / ".session.json"
    if session_file.exists():
        session_file.unlink()


def restore_session_from_storage():
    """Restaure la session depuis le fichier JSON si disponible."""
    import json
    if st.session_state.session_restored:
        return
    session_file = DATA_DIR / ".session.json"
    if session_file.exists():
        try:
            with open(session_file) as f:
                user_data = json.load(f)
            st.session_state.logged_in = True
            st.session_state.user = user_data
            st.session_state.page = "diagnostic"
            st.session_state.session_restored = True
            st.rerun()
        except Exception:
            st.session_state.session_restored = True
    else:
        st.session_state.session_restored = True


# =============================================================================
# FONCTIONS UTILITAIRES
# =============================================================================

def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def render_confidence_bar(score: float):
    pct = int(score * 100)
    if pct >= 70:
        css_class = "score-high"
    elif pct >= 40:
        css_class = "score-medium"
    else:
        css_class = "score-low"
    return f"""
    <div class="score-bar">
        <div class="score-fill {css_class}" style="width: {pct}%"></div>
    </div>
    <span style="font-size: 0.85rem; color: #666;">{pct}% de confiance</span>
    """


def render_tag(text: str, variant: str = "default"):
    css = "tag" if variant == "default" else f"tag-{variant}"
    return f'<span class="{css}">{text}</span>'


def render_header(title="\U0001f33f Docteur Agricole", subtitle="Diagnostic intelligent par Intelligence Artificielle"):
    st.markdown(f"""
    <div class="main-header">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


# =============================================================================
# PAGE : LOGIN / INSCRIPTION
# =============================================================================

def page_login():
    st.markdown("""
    <div style="text-align:center; margin-top:2rem; margin-bottom:1rem;">
        <div style="font-size:4rem;">\U0001f33f</div>
        <h1 style="font-weight:700; color:#222;">Docteur Agricole</h1>
        <p style="color:#666; font-size:1.1rem;">Diagnostic intelligent par IA</p>
    </div>
    """, unsafe_allow_html=True)

    tab_login, tab_register = st.tabs(["\U0001f511 Connexion", "\U0001f4dd Inscription"])

    with tab_login:
        with st.form("login_form"):
            st.markdown("**Connectez-vous a votre compte**")
            email = st.text_input("Email", placeholder="votre@email.com")
            password = st.text_input("Mot de passe", type="password", placeholder="Votre mot de passe")
            submitted = st.form_submit_button("Se connecter", use_container_width=True)

            if submitted:
                if not email or not password:
                    st.error("Veuillez remplir tous les champs.")
                else:
                    try:
                        from src.db import login as db_login
                        user = db_login(email, password)
                        if user:
                            user_data = {
                                "id": user["id"],
                                "email": user["email"],
                                "name": user["name"],
                                "role": user["role"],
                            }
                            st.session_state.logged_in = True
                            st.session_state.user = user_data
                            st.session_state.page = "diagnostic"
                            save_session_to_storage(user_data)
                            st.rerun()
                        else:
                            st.error("Email ou mot de passe incorrect.")
                    except Exception as e:
                        st.error(f"Erreur connexion : {e}")

    with tab_register:
        with st.form("register_form"):
            st.markdown("**Creez un nouveau compte**")
            reg_name = st.text_input("Nom complet", placeholder="Jean Dupont", key="reg_name")
            reg_email = st.text_input("Email", placeholder="votre@email.com", key="reg_email")
            reg_password = st.text_input("Mot de passe", type="password", placeholder="Min 6 caracteres", key="reg_pass")
            reg_password2 = st.text_input("Confirmer le mot de passe", type="password", key="reg_pass2")
            reg_submitted = st.form_submit_button("Creer mon compte", use_container_width=True)

            if reg_submitted:
                if not reg_name or not reg_email or not reg_password:
                    st.error("Tous les champs sont obligatoires.")
                elif len(reg_password) < 6:
                    st.error("Le mot de passe doit faire au moins 6 caracteres.")
                elif reg_password != reg_password2:
                    st.error("Les mots de passe ne correspondent pas.")
                else:
                    try:
                        from src.db import register_user
                        user = register_user(reg_email, reg_password, reg_name)
                        if user:
                            user_data = {
                                "id": user["id"],
                                "email": user["email"],
                                "name": user["name"],
                                "role": user["role"],
                            }
                            st.session_state.logged_in = True
                            st.session_state.user = user_data
                            st.session_state.page = "diagnostic"
                            save_session_to_storage(user_data)
                            st.rerun()
                        else:
                            st.error("Cet email est deja utilise.")
                    except Exception as e:
                        st.error(f"Erreur inscription : {e}")


# =============================================================================
# PAGE : DIAGNOSTIC (MODE AGRICULTEUR)
# =============================================================================

def page_diagnostic():
    render_header()

    st.markdown('<div class="card"><div class="card-title">\U0001f4f8 Nouvelle consultation</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])
    camera_input = None

    with col1:
        uploaded_file = st.file_uploader(
            "Photo",
            type=["jpg", "jpeg", "png"],
            label_visibility="collapsed"
        )

        if "show_camera" not in st.session_state:
            st.session_state.show_camera = False

        if not st.session_state.show_camera:
            if st.button("\U0001f4f7 Prendre une photo", use_container_width=True):
                st.session_state.show_camera = True
                st.rerun()
        else:
            camera_input = st.camera_input("Prenez votre photo")
            if st.button("Annuler la photo"):
                st.session_state.show_camera = False
                st.rerun()

        crop = st.selectbox(
            "\U0001f331 Culture",
            ["tomate", "mais", "arachide", "manioc", "riz", "haricot", "legume", "autre"],
            index=0
        )

        environment = st.selectbox(
            "\U0001f30d Environnement",
            ["serre", "plein champ", "potager", "jardin", "verger", "autre"],
            index=1
        )

    with col2:
        location = st.text_input(
            "\U0001f4cd Localisation",
            placeholder="Ex: Douala, Cameroun"
        )

        # Microphone - reconnaissance vocale
        st.markdown("**\U0001f3a4 Ou parlez a la place :**")

        mic_html = """
        <div id="mic-container">
            <button id="mic-btn" onclick="startListening()" style="
                background: linear-gradient(135deg, #00897b, #00695c);
                color: white;
                border: none;
                border-radius: 50px;
                padding: 0.7rem 1.5rem;
                font-weight: 600;
                font-size: 0.95rem;
                cursor: pointer;
                width: 100%;
                min-height: 48px;
                box-shadow: 0 4px 12px rgba(0,105,92,0.3);
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 8px;
            ">&#127908; Parler</button>
        </div>

        <script>
        function startListening() {
            var SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRecognition) {
                alert('Votre navigateur ne supporte pas la reconnaissance vocale. Utilisez Chrome ou Edge.');
                return;
            }
            var recognition = new SpeechRecognition();
            recognition.lang = 'fr-FR';
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            var btn = document.getElementById('mic-btn');
            btn.innerText = '\\u23F0 Ecoute en cours...';
            btn.style.background = '#c62828';

            recognition.onresult = function(event) {
                var transcript = event.results[0][0].transcript;
                // Inserer dans le textarea Streamlit
                var textAreas = window.parent.document.querySelectorAll('textarea');
                for (var i = 0; i < textAreas.length; i++) {
                    if (textAreas[i].value === '' || textAreas[i].placeholder.indexOf('sympt') !== -1) {
                        var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
                        setter.call(textAreas[i], transcript);
                        textAreas[i].dispatchEvent(new Event('input', { bubbles: true }));
                        break;
                    }
                }
                btn.innerHTML = '&#127908; Parler';
                btn.style.background = 'linear-gradient(135deg, #00897b, #00695c)';
            };

            recognition.onerror = function(event) {
                btn.innerHTML = '&#127908; Parler';
                btn.style.background = 'linear-gradient(135deg, #00897b, #00695c)';
                alert('Erreur: ' + event.error);
            };

            recognition.onend = function() {
                btn.innerHTML = '&#127908; Parler';
                btn.style.background = 'linear-gradient(135deg, #00897b, #00695c)';
            };

            recognition.start();
        }
        </script>
        """
        components.html(mic_html, height=80)

        # Microphone + description integres
        st.markdown("**\U0001f4dd Decrivez les symptomes observes :**")

        user_notes = st.text_area(
            "\U0001f4dd Observation",
            placeholder="Ex: Les feuilles jaunissent, il y a des taches brunes...",
            height=120,
            key="user_notes_input"
        )

        # Bouton micro via JavaScript global (hors iframe)
        mic_global_html = """
        <script>
        function startMicGlobal() {
            var SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRecognition) {
                alert('Utilisez Chrome ou Edge pour la reconnaissance vocale.');
                return;
            }
            var recognition = new SpeechRecognition();
            recognition.lang = 'fr-FR';
            recognition.interimResults = false;

            // Changer le texte du bouton
            var btns = document.querySelectorAll('button');
            for (var i = 0; i < btns.length; i++) {
                if (btns[i].innerText.indexOf('Parler') !== -1) {
                    btns[i].innerText = '🔴 Ecoute...';
                    btns[i].style.background = '#c62828';
                    break;
                }
            }

            recognition.onresult = function(event) {
                var transcript = event.results[0][0].transcript;
                // Trouver le textarea Streamlit et y ecrire
                var textareas = document.querySelectorAll('textarea');
                for (var i = 0; i < textareas.length; i++) {
                    if (textareas[i].value.indexOf('jaunissent') !== -1 || 
                        textareas[i].value.indexOf('Observation') !== -1 ||
                        textareas[i].value === '') {
                        var setter = Object.getOwnPropertyDescriptor(
                            window.HTMLTextAreaElement.prototype, 'value'
                        ).set;
                        setter.call(textareas[i], transcript);
                        textareas[i].dispatchEvent(new Event('input', { bubbles: true }));
                        break;
                    }
                }
                // Restaurer le bouton
                var btns2 = document.querySelectorAll('button');
                for (var j = 0; j < btns2.length; j++) {
                    if (btns2[j].innerText.indexOf('Ecoute') !== -1) {
                        btns2[j].innerText = '🎤 Parler';
                        btns2[j].style.background = 'linear-gradient(135deg, #00897b, #00695c)';
                        break;
                    }
                }
            };

            recognition.onerror = function() {
                var btns3 = document.querySelectorAll('button');
                for (var k = 0; k < btns3.length; k++) {
                    if (btns3[k].innerText.indexOf('Ecoute') !== -1) {
                        btns3[k].innerText = '🎤 Parler';
                        btns3[k].style.background = 'linear-gradient(135deg, #00897b, #00695c)';
                        break;
                    }
                }
            };

            recognition.onend = function() {
                var btns4 = document.querySelectorAll('button');
                for (var l = 0; l < btns4.length; l++) {
                    if (btns4[l].innerText.indexOf('Ecoute') !== -1) {
                        btns4[l].innerText = '🎤 Parler';
                        btns4[l].style.background = 'linear-gradient(135deg, #00897b, #00695c)';
                        break;
                    }
                }
            };

            recognition.start();
        }
        </script>
        """
        components.html(mic_global_html, height=0)

        col_mic1, col_mic2 = st.columns([3, 1])
        with col_mic2:
            st.markdown(
                '<button onclick="startMicGlobal()" style="'
                'background:linear-gradient(135deg,#00897b,#00695c);'
                'color:white;border:none;border-radius:50px;'
                'padding:0.5rem 1rem;width:100%;min-height:42px;'
                'font-weight:600;font-size:0.9rem;cursor:pointer;'
                'box-shadow:0 3px 10px rgba(0,105,92,0.3);'
                'margin-top:28px;">🎤 Parler</button>',
                unsafe_allow_html=True
            )

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("")
    col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
    with col_btn2:
        analyze_clicked = st.button("Analyser et diagnostiquer", use_container_width=True, key="analyze_btn")

    if analyze_clicked:
        if not user_notes.strip():
            st.error("Veuillez decrire vos observations avant de lancer l'analyse.")
            return

        image_path = None
        image_data = camera_input if camera_input is not None else uploaded_file
        if image_data is not None:
            img_dir = DATA_DIR / "uploads"
            img_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = image_data.name.split(".")[-1] if "." in image_data.name else "jpg"
            image_path = str(img_dir / f"upload_{timestamp}.{ext}")
            with open(image_path, "wb") as f:
                f.write(image_data.getbuffer())

        with st.spinner("Analyse en cours... Les agents travaillent pour vous."):
            try:
                result = run_async(run_consultation({
                    "crop": crop,
                    "environment": environment,
                    "user_notes": user_notes,
                    "location": location or None,
                    "language": "fr",
                    "image_path": image_path
                }, thread_id=f"streamlit_{datetime.now().strftime('%Y%m%d_%H%M%S')}"))
            except Exception as e:
                st.error(f"Erreur lors de l'analyse : {e}")
                return

        st.markdown("---")
        st.markdown('<div class="card"><div class="card-title">\U0001f4cb Resultat du diagnostic</div>', unsafe_allow_html=True)

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Confiance", f"{int(result.get('confidence_score', 0) * 100)}%")
        with m2:
            st.metric("Qualite", f"{int(result.get('quality_score', 0) * 100)}%")
        with m3:
            st.metric("Iterations", result.get("iteration", 1))
        with m4:
            st.metric("Documents", result.get("total_chunks_found", 0))

        st.markdown(render_confidence_bar(result.get("confidence_score", 0)), unsafe_allow_html=True)
        st.markdown("---")

        final_answer = result.get("final_answer", "Aucun diagnostic disponible.")
        st.markdown(sanitize_text(final_answer))

        hypotheses = result.get("hypotheses", [])
        if hypotheses:
            st.markdown("---")
            st.markdown("**\U0001f50d Hypotheses detectees :**")
            for h in hypotheses[:5]:
                st.markdown(render_tag(h), unsafe_allow_html=True)

        if result.get("has_image"):
            with st.expander("\U0001f441\ufe0f Analyse de l'image (Agent Vision)"):
                st.write(result.get("vision_analysis", "N/A"))
                symptoms = result.get("vision_symptoms", [])
                if symptoms:
                    for s in symptoms:
                        st.markdown(f"- {s}")

        with st.expander("\U0001f52c Question technique generee"):
            st.write(result.get("structured_question", "N/A"))

        critique = result.get("critique_report", "")
        if critique:
            with st.expander("\U0001f4dd Rapport de qualite (Agent Critique)"):
                st.write(critique)

        errors = result.get("errors", [])
        if errors:
            with st.expander("\u26a0\ufe0f Alertes et warnings"):
                for e in errors:
                    st.warning(e)

        st.markdown('</div>', unsafe_allow_html=True)

        pdf_path = result.get("pdf_path")
        if pdf_path and Path(pdf_path).exists():
            st.markdown("")
            col_dl1, col_dl2, col_dl3 = st.columns([1, 2, 1])
            with col_dl2:
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        label="T\u2193 Telecharger le rapport PDF",
                        data=f,
                        file_name=result.get("pdf_filename", "rapport.pdf"),
                        mime="application/pdf",
                        use_container_width=True,
                        key="dl_pdf_main"
                    )


# =============================================================================
# PAGE : HISTORIQUE
# =============================================================================

def page_historique():
    render_header()

    st.markdown('<div class="card"><div class="card-title">\U0001f4da Historique des consultations</div>', unsafe_allow_html=True)

    try:
        from src.db import list_consultations, list_consultations_by_user

        user = st.session_state.user
        is_admin = user and user.get("role") == "admin"

        col_f1, col_f2 = st.columns(2)
        with col_f1:
            filter_crop = st.selectbox("Filtrer par culture", ["Toutes", "tomate", "mais", "arachide", "manioc", "riz", "haricot", "legume", "autre"])
        with col_f2:
            limit = st.slider("Nombre de resultats", 5, 100, 20)

        if is_admin:
            consultations = list_consultations(limit=limit)
        else:
            consultations = list_consultations_by_user(user["id"], limit=limit) if user else []

        if filter_crop != "Toutes":
            consultations = [c for c in consultations if c["crop"] == filter_crop]

        if not consultations:
            st.info("Aucune consultation trouvee.")
            st.markdown('</div>', unsafe_allow_html=True)
            return

        st.write(f"**{len(consultations)} consultation(s) trouvee(s)**")

        for c in consultations:
            created = c.get("created_at", "")
            if hasattr(created, "strftime"):
                date_str = created.strftime("%d/%m/%Y %H:%M")
            else:
                date_str = str(created)

            crop_label = c.get("crop", "?").upper()
            c_id = c.get("id", "?")

            with st.expander(f"\U0001f331 {crop_label} | ID #{c_id} | {date_str}"):

                # Infos de base
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.write(f"**Environnement :** {c.get('environment', 'N/A')}")
                    st.write(f"**Localisation :** {c.get('location', 'N/A')}")
                    st.write(f"**Modele :** {c.get('model_name', 'N/A')}")
                with col2:
                    st.write(f"**ID :** {c.get('id', 'N/A')}")
                    if c.get("image_path"):
                        img_path = Path(c["image_path"])
                        if img_path.exists():
                            st.image(str(img_path), width=200)

                # Observation de l'utilisateur
                user_notes = c.get("user_notes", "")
                if user_notes:
                    st.markdown("**Observation :**")
                    st.info(user_notes)

                st.markdown("---")

                # DIAGNOSTIC COMPLET (lisible directement)
                answer = c.get("answer", "")
                if answer:
                    st.markdown("**Diagnostic :**")
                    st.text_area(
                        "Rapport complet",
                        value=sanitize_text(answer),
                        height=300,
                        disabled=True,
                        key=f"answer_{c_id}",
                        label_visibility="collapsed"
                    )

                st.markdown("---")

                # Bouton PDF en bas, bien visible et separe
                st.markdown("**\U0001f4c4 Rapport PDF**")
                pdf_path = c.get("pdf_path")
                pdf_available = pdf_path and Path(pdf_path).exists()

                if not pdf_available:
                    if st.button(f"\U0001f4c4 Generer le PDF pour cette consultation", key=f"gen_pdf_{c_id}"):
                        with st.spinner("Generation du PDF..."):
                            try:
                                new_pdf_path = generate_pdf_from_consultation(c)
                                from src.db import get_connection
                                conn = get_connection()
                                with conn:
                                    with conn.cursor() as cur:
                                        cur.execute(
                                            "UPDATE consultations SET pdf_path = %s WHERE id = %s;",
                                            (new_pdf_path, c_id)
                                        )
                                conn.close()
                                st.success("PDF genere !")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Erreur generation PDF : {e}")
                else:
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            label="T\u2193",
                            data=f,
                            file_name=Path(pdf_path).name,
                            mime="application/pdf",
                            key=f"dl_pdf_{c_id}",
                        )

    except Exception as e:
        st.error(f"Erreur chargement historique : {e}")

    st.markdown('</div>', unsafe_allow_html=True)


# =============================================================================
# PAGE : PARAMETRES
# =============================================================================

def page_parametres():
    render_header()

    user = st.session_state.user
    if not user:
        st.error("Vous devez etre connecte.")
        return

    tab_profil, tab_mdp = st.tabs(["\U0001f464 Mon profil", "\U0001f512 Changer le mot de passe"])

    with tab_profil:
        st.markdown('<div class="card"><div class="card-title">Informations du compte</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Nom", value=user.get("name", ""), disabled=True, key="prof_name")
            st.text_input("Email", value=user.get("email", ""), disabled=True, key="prof_email")
        with col2:
            st.text_input("Role", value=user.get("role", "user"), disabled=True, key="prof_role")
            st.text_input("ID", value=str(user.get("id", "")), disabled=True, key="prof_id")

        st.markdown('</div>', unsafe_allow_html=True)

    with tab_mdp:
        st.markdown('<div class="card"><div class="card-title">Changer le mot de passe</div>', unsafe_allow_html=True)

        with st.form("password_form"):
            old_pass = st.text_input("Mot de passe actuel", type="password")
            new_pass = st.text_input("Nouveau mot de passe", type="password", placeholder="Min 6 caracteres")
            new_pass2 = st.text_input("Confirmer le nouveau mot de passe", type="password")
            pwd_submitted = st.form_submit_button("Mettre a jour", use_container_width=True)

            if pwd_submitted:
                if not old_pass or not new_pass:
                    st.error("Tous les champs sont obligatoires.")
                elif len(new_pass) < 6:
                    st.error("Le nouveau mot de passe doit faire au moins 6 caracteres.")
                elif new_pass != new_pass2:
                    st.error("Les mots de passe ne correspondent pas.")
                else:
                    try:
                        from src.db import change_password
                        ok = change_password(user["id"], old_pass, new_pass)
                        if ok:
                            st.success("Mot de passe mis a jour avec succes !")
                        else:
                            st.error("Le mot de passe actuel est incorrect.")
                    except Exception as e:
                        st.error(f"Erreur : {e}")

        st.markdown('</div>', unsafe_allow_html=True)


# =============================================================================
# PAGE : ADMIN
# =============================================================================

def page_admin():
    render_header()

    user = st.session_state.user
    if not user or user.get("role") != "admin":
        st.error("Acces reserve aux administrateurs.")
        return

    st.success(f"Connecte en tant qu'administrateur : {user.get('name', user.get('email'))}")

    tab1, tab2, tab3, tab4 = st.tabs([
        "\U0001f4c4 Ingestion PDF",
        "\U0001f465 Utilisateurs",
        "\U0001f4ca Statistiques",
        "\U0001f527 Systeme"
    ])

    with tab1:
        st.markdown("**Ajouter des fichiers PDF de reference**")
        st.info(f"PDFs actuels dans : `{PDFS_ADMIN_DIR}`")

        pdfs = list(PDFS_ADMIN_DIR.glob("*.pdf"))
        if pdfs:
            st.write(f"**{len(pdfs)} PDF(s) existant(s) :**")
            for pdf in pdfs:
                st.markdown(f"- {pdf.name}")
        else:
            st.warning("Aucun PDF dans le dossier admin.")

        uploaded_pdfs = st.file_uploader(
            "Ajouter des PDFs",
            type=["pdf"],
            accept_multiple_files=True,
            key="admin_pdf_upload"
        )

        if uploaded_pdfs:
            for pdf in uploaded_pdfs:
                save_path = PDFS_ADMIN_DIR / pdf.name
                with open(save_path, "wb") as f:
                    f.write(pdf.getbuffer())
                st.success(f"\u2705 {pdf.name} sauvegarde")

            if st.button("Lancer l'ingestion dans Chroma", key="ingest_btn"):
                with st.spinner("Ingestion en cours..."):
                    try:
                        from src.ingestion_admin import main as ingest_main
                        ingest_main()
                        st.success("Ingestion terminee avec succes !")
                    except Exception as e:
                        st.error(f"Erreur ingestion : {e}")

    with tab2:
        st.markdown("**Gestion des utilisateurs**")

        with st.form("add_user_form", clear_on_submit=True):
            st.markdown("**Ajouter un utilisateur**")
            col_a, col_b = st.columns(2)
            with col_a:
                new_name = st.text_input("Nom", key="new_u_name")
                new_email = st.text_input("Email", key="new_u_email")
            with col_b:
                new_pass = st.text_input("Mot de passe", type="password", key="new_u_pass")
                new_role = st.selectbox("Role", ["user", "admin"], key="new_u_role")

            if st.form_submit_button("Ajouter"):
                if new_name and new_email and new_pass:
                    try:
                        from src.db import register_user
                        result = register_user(new_email, new_pass, new_name, new_role)
                        if result:
                            st.success(f"Utilisateur {new_name} cree !")
                            st.rerun()
                        else:
                            st.error("Cet email existe deja.")
                    except Exception as e:
                        st.error(f"Erreur : {e}")
                else:
                    st.error("Tous les champs sont obligatoires.")

        st.markdown("---")

        try:
            from src.db import list_users, delete_user, update_user_role
            users = list_users()

            if users:
                for u in users:
                    with st.expander(f"{u['name']} ({u['email']}) - {u['role']}"):
                        col1, col2, col3 = st.columns([2, 1, 1])
                        with col1:
                            st.write(f"**ID :** {u['id']}")
                            st.write(f"**Role :** {u['role']}")
                            st.write(f"**Cree le :** {u.get('created_at', 'N/A')}")
                        with col2:
                            if u["id"] != user["id"]:
                                new_role_val = st.selectbox(
                                    "Changer role",
                                    ["user", "admin"],
                                    index=0 if u["role"] == "user" else 1,
                                    key=f"role_{u['id']}"
                                )
                                if st.button("Sauvegarder", key=f"save_role_{u['id']}"):
                                    update_user_role(u["id"], new_role_val)
                                    st.success("Role mis a jour !")
                                    st.rerun()
                        with col3:
                            if u["id"] != user["id"]:
                                if st.button("\U0001f5d1 Supprimer", key=f"del_{u['id']}"):
                                    delete_user(u["id"])
                                    st.warning(f"{u['name']} supprime.")
                                    st.rerun()
            else:
                st.info("Aucun utilisateur.")
        except Exception as e:
            st.error(f"Erreur : {e}")

    with tab3:
        st.markdown("**Statistiques globales**")
        try:
            from src.db import list_consultations, list_users
            consultations = list_consultations(limit=10000)
            users = list_users()

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Total consultations", len(consultations))
            with c2:
                cultures = set(c["crop"] for c in consultations)
                st.metric("Cultures differentes", len(cultures))
            with c3:
                st.metric("Utilisateurs", len(users))
            with c4:
                if consultations:
                    confs = [c.get("confidence_score", 0) for c in consultations if c.get("confidence_score")]
                    avg_conf = sum(confs) / max(len(confs), 1)
                    st.metric("Confiance moyenne", f"{int(avg_conf * 100)}%")

            if consultations:
                st.markdown("**Repartition par culture :**")
                crop_counts = {}
                for c in consultations:
                    crop = c["crop"]
                    crop_counts[crop] = crop_counts.get(crop, 0) + 1
                for crop, count in sorted(crop_counts.items(), key=lambda x: -x[1]):
                    st.markdown(f"- **{crop.upper()}** : {count} consultation(s)")
        except Exception as e:
            st.error(f"Erreur : {e}")

    with tab4:
        st.markdown("**Etat du systeme**")
        st.write(f"- **ChromaDB** : `{CHROMA_DIR}`")
        exists_chroma = CHROMA_DIR.exists()
        st.write(f"  - Existe : {'Oui' if exists_chroma else 'Non'}")

        st.write(f"- **PDFs Admin** : `{PDFS_ADMIN_DIR}`")
        exists_pdfs = PDFS_ADMIN_DIR.exists()
        st.write(f"  - Existe : {'Oui' if exists_pdfs else 'Non'}")

        if exists_pdfs:
            pdf_count = len(list(PDFS_ADMIN_DIR.glob("*.pdf")))
            st.write(f"  - Nombre de PDFs : {pdf_count}")

        st.write(f"- **Data dir** : `{DATA_DIR}`")
        st.write(f"  - Existe : {'Oui' if DATA_DIR.exists() else 'Non'}")


# =============================================================================
# SIDEBAR + NAVIGATION
# =============================================================================

def main():
    user = st.session_state.user
    logged_in = st.session_state.logged_in

    # Restaurer la session depuis localStorage si pas connecte
    if not logged_in or not user:
        restore_session_from_storage()
        logged_in = st.session_state.logged_in
        user = st.session_state.user

    if not logged_in or not user:
        page_login()
        return

    with st.sidebar:
        st.markdown("# \U0001f33f")
        st.markdown("**Docteur Agricole**")
        st.markdown("---")

        user_name = user.get("name", user.get("email", "User"))
        user_role = user.get("role", "user")
        role_label = "Admin" if user_role == "admin" else "Agriculteur"
        st.markdown(f'<div class="user-badge">\U0001f464 {user_name}<br/>{role_label}</div>', unsafe_allow_html=True)

        st.markdown("---")

        nav_options = ["\U0001f52c Diagnostic", "\U0001f4da Historique", "\U0001f527 Parametres"]
        if user_role == "admin":
            nav_options.append("\u2699\ufe0f Admin")

        page = st.radio(
            "Navigation",
            nav_options,
            label_visibility="collapsed"
        )

        st.markdown("---")

        if st.button("\U0001f6aa Deconnexion", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.session_state.page = "login"
            clear_session_from_storage()
            st.rerun()

        st.markdown(
            '<small style="color:rgba(255,255,255,0.6)">Propulse par IA<br/>v2.0.0</small>',
            unsafe_allow_html=True
        )

    if page == "\U0001f52c Diagnostic":
        page_diagnostic()
    elif page == "\U0001f4da Historique":
        page_historique()
    elif page == "\U0001f527 Parametres":
        page_parametres()
    elif page == "\u2699\ufe0f Admin":
        page_admin()


if __name__ == "__main__":
    main()

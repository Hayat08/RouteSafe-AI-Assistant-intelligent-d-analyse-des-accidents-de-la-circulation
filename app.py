import asyncio
import json
import threading
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from agent import run_agent
from viz import make_dashboard


# ==================================================
# 1. CONFIGURATION
# ==================================================

APP_NAME = "RouteSafe"

# Chiffres affichés sur l'écran d'accueil (à adapter si besoin)
STATS = [
    ("2024", "année étudiée"),
    ("54 402", "accidents corporels"),
    ("BAAC", "source : ONISR, data.gouv.fr"),
]

SUGGESTIONS = [
    "Combien d'accidents y a-t-il eu en 2024 ?",
    "Quels sont les 15 départements les plus touchés ?",
    "Quels mois comptent le plus d'accidents ?",
]

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_PATH = BASE_DIR / "assets" / "dashboard.html"
HISTORY_PATH = BASE_DIR / "historique" / "conversations.json"

st.set_page_config(
    page_title=f"{APP_NAME} | Accidents de la route",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================================================
# 2. STYLE
# ==================================================

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&family=Sora:wght@600;700&display=swap');

:root {
    --asphalt: #1C2230;
    --paper: #F5F6F8;
    --line: #E3E6EC;
    --muted: #667085;
    --amber: #FFB000;
    --ok: #2E9E6B;
    --ko: #D64545;
}

/* Base */
.stApp {
    background: var(--paper);
    color: var(--asphalt);
    font-family: 'Manrope', sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
.stApp button, .stApp input, .stApp textarea {
    font-family: inherit;
}
.block-container {
    max-width: 1080px;
    padding-top: 2.2rem;
    padding-bottom: 6rem;
}
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { visibility: hidden; }

/* Barre latérale */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid var(--line);
}
.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 4px 0 6px 0;
}
.brand-name {
    font-family: 'Sora', sans-serif;
    font-weight: 700;
    font-size: 21px;
    color: var(--asphalt);
}
.lights {
    display: flex;
    flex-direction: column;
    gap: 3px;
    background: var(--asphalt);
    padding: 6px 5px;
    border-radius: 8px;
}
.lights i {
    display: block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
}
.lights i:nth-child(1) { background: #FF5A52; }
.lights i:nth-child(2) { background: var(--amber); }
.lights i:nth-child(3) { background: #3DDC97; }
.brand-sub {
    color: var(--muted);
    font-size: 13px;
    margin: 0 0 18px 0;
}
.side-title {
    font-weight: 700;
    font-size: 13px;
    color: var(--muted);
    margin: 14px 0 6px 0;
}
.status {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 13px;
    color: var(--muted);
    margin: 6px 0;
}
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot.ok { background: var(--ok); }
.dot.ko { background: var(--ko); }
.dot.wait { background: var(--amber); }

/* Bandeau d'accueil : la route */
.hero {
    background: var(--asphalt);
    border-radius: 24px;
    padding: 40px 44px 34px 44px;
    margin-bottom: 18px;
}
.hero h1 {
    font-family: 'Sora', sans-serif;
    color: #FFFFFF !important;
    font-size: 36px;
    line-height: 1.2;
    font-weight: 700;
    letter-spacing: -0.02em;
    max-width: 640px;
    margin: 0 0 12px 0;
    padding: 0;
}
.hero p {
    color: #B9C2D3;
    font-size: 16px;
    max-width: 560px;
    margin: 0;
}
.roadline {
    height: 4px;
    margin-top: 30px;
    border-radius: 2px;
    background: repeating-linear-gradient(
        90deg, var(--amber) 0 38px, transparent 38px 70px
    );
}

/* Chiffres clés */
.stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    background: #FFFFFF;
    border: 1px solid var(--line);
    border-radius: 18px;
    margin-bottom: 26px;
}
.stat { padding: 18px 24px; }
.stat + .stat { border-left: 1px solid var(--line); }
.stat b {
    display: block;
    font-family: 'Sora', sans-serif;
    font-size: 24px;
    color: var(--asphalt);
}
.stat span { font-size: 13px; color: var(--muted); }

/* Titres de page */
.page-title {
    font-family: 'Sora', sans-serif;
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0 0 4px 0;
    padding: 0;
}
.page-sub { color: var(--muted); margin: 0 0 22px 0; }

/* Boutons */
.stButton > button {
    background: #FFFFFF;
    color: var(--asphalt);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 0.6rem 1rem;
    font-weight: 600;
    text-align: left;
    transition: border-color .15s, background .15s;
}
.stButton > button:hover {
    border-color: var(--amber);
    background: #FFF9E8;
    color: var(--asphalt);
}
.stButton > button:focus-visible {
    outline: 3px solid var(--amber);
    outline-offset: 2px;
}

/* Conversation */
[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 16px 20px;
}
[data-testid="stChatInput"] {
    border-radius: 16px;
    border: 1px solid var(--line);
}
[data-testid="stExpander"] {
    border: 1px solid var(--line);
    border-radius: 12px;
    background: #FBFBFC;
}

/* Page « À propos » */
.step {
    background: #FFFFFF;
    border: 1px solid var(--line);
    border-left: 4px solid var(--amber);
    border-radius: 14px;
    padding: 16px 18px;
    height: 100%;
}
.step b { display: block; margin-bottom: 4px; }
.step span { font-size: 14px; color: var(--muted); }
</style>
""",
    unsafe_allow_html=True,
)


# ==================================================
# 3. FONCTIONS UTILITAIRES
# ==================================================

@st.cache_data(ttl=20)
def verifier_ollama() -> bool:
    """Vérifie si le serveur Ollama répond (résultat gardé 20 s)."""
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2):
            return True
    except Exception:
        return False


@st.cache_resource
def get_loop():
    """Boucle asyncio unique, gardée ouverte pendant toute la session.

    asyncio.run() ouvre puis ferme une boucle à chaque question, ce qui casse
    les clients (MCP, Ollama) réutilisés d'une question à l'autre
    ("Event loop is closed"). Ici, la boucle tourne dans un thread dédié.
    """
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return loop


def executer_agent(question: str, thread_id: str):
    """Appelle l'agent. Retourne (réponse, étapes, succès)."""
    try:
        futur = asyncio.run_coroutine_threadsafe(
            run_agent(question, thread_id), get_loop()
        )
        reponse, etapes = futur.result(timeout=300)
        reponse = str(reponse)
        # run_agent renvoie parfois l'erreur sous forme de texte
        succes = not reponse.startswith("Erreur")
        return reponse, list(etapes or []), succes
    except Exception as e:
        message = f"L'agent n'a pas pu répondre : {e}"
        if not verifier_ollama():
            message += "\n\nOllama semble arrêté. Lancez-le puis posez à nouveau votre question."
        return message, [], False


def generer_dashboard():
    """Génère le tableau de bord avec l'outil make_dashboard."""
    try:
        make_dashboard.invoke({})
        return True, ""
    except Exception as e:
        return False, str(e)


def afficher_etapes(etapes):
    if etapes:
        with st.expander("Voir les étapes de l'agent"):
            for etape in etapes:
                st.write(etape)


def titre_page(titre: str, sous_titre: str = ""):
    st.markdown(
        f'<h2 class="page-title">{titre}</h2><p class="page-sub">{sous_titre}</p>',
        unsafe_allow_html=True,
    )


def choisir_suggestion(texte: str):
    st.session_state.pending = texte


def charger_historique() -> list:
    """Lit les conversations enregistrées (liste vide si aucune)."""
    try:
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def sauvegarder_conversation():
    """Enregistre la conversation en cours dans historique/conversations.json."""
    messages = st.session_state.messages
    if not messages:
        return

    thread_id = st.session_state.thread_id
    conversations = charger_historique()
    existante = next((c for c in conversations if c["id"] == thread_id), None)

    premiere_question = next(
        (m["content"] for m in messages if m["role"] == "user"), "Conversation"
    )
    titre = premiere_question if len(premiere_question) <= 34 else premiere_question[:31] + "..."

    entree = {
        "id": thread_id,
        "titre": titre,
        "date": existante["date"] if existante else datetime.now().strftime("%d/%m/%Y %H:%M"),
        "messages": messages,
    }
    conversations = [c for c in conversations if c["id"] != thread_id]
    conversations.insert(0, entree)  # la plus récente en premier

    try:
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_PATH.write_text(
            json.dumps(conversations, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
    except Exception as e:
        st.warning(f"Historique non enregistré : {e}")


def ouvrir_conversation(conv_id: str):
    """Recharge une ancienne conversation dans l'assistant."""
    for conv in charger_historique():
        if conv["id"] == conv_id:
            st.session_state.messages = conv["messages"]
            st.session_state.thread_id = conv["id"]
            st.session_state.pending = None
            st.session_state.page = "Assistant"
            break


def poser_question(question: str):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="👤"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="🚦"):
        with st.spinner("Analyse des données en cours..."):
            reponse, etapes, ok = executer_agent(question, st.session_state.thread_id)
        if ok:
            st.markdown(reponse)
        else:
            st.error(reponse)
        afficher_etapes(etapes)

    st.session_state.messages.append(
        {"role": "assistant", "content": reponse, "steps": etapes, "error": not ok}
    )
    sauvegarder_conversation()


# ==================================================
# 4. SESSION
# ==================================================

st.session_state.setdefault("messages", [])
st.session_state.setdefault("thread_id", str(uuid.uuid4()))
st.session_state.setdefault("pending", None)


# ==================================================
# 5. BARRE LATÉRALE
# ==================================================

with st.sidebar:
    st.markdown(
        f"""
<div class="brand">
<div class="lights"><i></i><i></i><i></i></div>
<div class="brand-name">{APP_NAME}</div>
</div>
<p class="brand-sub">L'assistant des accidents de la route</p>
""",
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        ["Assistant", "Tableau de bord", "À propos"],
        label_visibility="collapsed",
        key="page",
    )

    st.divider()

    if st.button("Nouvelle conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.pending = None
        st.rerun()

    conversations = charger_historique()
    if conversations:
        st.markdown(
            '<p class="side-title">Historique des discussions</p>',
            unsafe_allow_html=True,
        )
        for conv in conversations[:8]:
            st.button(
                conv["titre"],
                key=f"hist_{conv['id']}",
                on_click=ouvrir_conversation,
                args=(conv["id"],),
                help=conv["date"],
                use_container_width=True,
            )

    st.divider()

    ollama_ok = verifier_ollama()
    st.markdown(
        f'<div class="status"><span class="dot {"ok" if ollama_ok else "ko"}"></span>'
        f'Ollama {"connecté" if ollama_ok else "indisponible"}</div>',
        unsafe_allow_html=True,
    )
    dash_ok = DASHBOARD_PATH.exists()
    st.markdown(
        f'<div class="status"><span class="dot {"ok" if dash_ok else "wait"}"></span>'
        f'Tableau de bord {"prêt" if dash_ok else "à générer"}</div>',
        unsafe_allow_html=True,
    )


# ==================================================
# 6. PAGE : ASSISTANT
# ==================================================

if page == "Assistant":

    # Question saisie ou suggestion cliquée
    question = st.chat_input("Posez votre question sur les accidents de 2024")
    if not question and st.session_state.pending:
        question = st.session_state.pending
    st.session_state.pending = None

    # Écran d'accueil tant qu'il n'y a pas de conversation
    if not st.session_state.messages and not question:
        st.markdown(
            """
<div class="hero">
<h1>Les accidents de la route en 2024, une question à la fois</h1>
<p>Posez votre question en français. L'assistant interroge les données BAAC et vous répond avec des chiffres.</p>
<div class="roadline"></div>
</div>
""",
            unsafe_allow_html=True,
        )

        stats_html = "".join(
            f"<div class='stat'><b>{valeur}</b><span>{libelle}</span></div>"
            for valeur, libelle in STATS
        )
        st.markdown(f'<div class="stats">{stats_html}</div>', unsafe_allow_html=True)

        st.markdown("**Pour commencer**")
        colonnes = st.columns(len(SUGGESTIONS))
        for col, texte in zip(colonnes, SUGGESTIONS):
            with col:
                st.button(
                    texte,
                    key=f"sugg_{texte}",
                    on_click=choisir_suggestion,
                    args=(texte,),
                    use_container_width=True,
                )
    else:
        titre_page("Assistant", "Interrogez les accidents corporels de 2024.")

    # Historique
    for message in st.session_state.messages:
        with st.chat_message(
            message["role"], avatar="🚦" if message["role"] == "assistant" else "👤"
        ):
            if message.get("error"):
                st.error(message["content"])
            else:
                st.markdown(message["content"])
            afficher_etapes(message.get("steps"))

    if question:
        poser_question(question)


# ==================================================
# 7. PAGE : TABLEAU DE BORD
# ==================================================

elif page == "Tableau de bord":

    entete, action = st.columns([4, 1])
    with entete:
        titre_page("Tableau de bord", "Les graphiques clés des accidents corporels de 2024.")
    with action:
        st.write("")
        actualiser = st.button("Actualiser", use_container_width=True)

    if actualiser or not DASHBOARD_PATH.exists():
        with st.spinner("Génération des graphiques..."):
            ok, erreur = generer_dashboard()
        if not ok:
            st.error(f"La génération du tableau de bord a échoué : {erreur}")

    if DASHBOARD_PATH.exists():
        try:
            html = DASHBOARD_PATH.read_text(encoding="utf-8")
            components.html(html, height=900, scrolling=True)
        except Exception as e:
            st.error(f"Impossible d'afficher le tableau de bord : {e}")


# ==================================================
# 8. PAGE : À PROPOS
# ==================================================

else:
    titre_page(
        "À propos",
        "Un assistant qui répond aux questions sur les accidents corporels de la circulation.",
    )

    etapes_projet = [
        ("Votre question", "Saisie en langage naturel dans l'assistant."),
        ("Agent LangGraph", "Un agent ReAct choisit les outils à utiliser."),
        ("Outils FastMCP", "Les outils interrogent la base SQLite des accidents."),
        ("Réponse et graphiques", "Résultats en texte, graphiques Plotly dans le tableau de bord."),
    ]
    colonnes = st.columns(len(etapes_projet))
    for col, (titre, texte) in zip(colonnes, etapes_projet):
        with col:
            st.markdown(
                f'<div class="step"><b>{titre}</b><span>{texte}</span></div>',
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown("**Source des données**")
    st.markdown(
        "Bases de données annuelles des accidents corporels de la circulation (BAAC), "
        "publiées par l'ONISR sur "
        "[data.gouv.fr](https://www.data.gouv.fr/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025)."
    )
    st.info("Cette application ne couvre que l'année 2024.")
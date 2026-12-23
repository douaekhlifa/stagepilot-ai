"""Point d'entrée : streamlit run app/main.py"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from app import state  # noqa: E402
from app.ui import theme  # noqa: E402
from app.views import (accueil, analyse, assistant, auth, candidatures, cv, ecarts, entretien,  # noqa: E402
                       modeles, nouvelle_offre, parcours, profil, recherche)

st.set_page_config(page_title="StagePilot AI", page_icon=str(Path(__file__).resolve().parent / "static/logo.svg"), layout="wide")
theme.inject()
state.warm()

if "user_id" not in st.session_state:
    st.navigation([st.Page(auth.render, title="Connexion", url_path="connexion")], position="hidden").run()
    st.stop()


def page(module, key: str, title: str, icon: str, default: bool = False):
    p = st.Page(module.render, title=title, icon=f":material/{icon}:", url_path=key, default=default)
    state.PAGES[key] = p
    return p


nav = st.navigation({
    "Explorer": [page(accueil, "accueil", "Tableau de bord", "space_dashboard", True),
                 page(recherche, "recherche", "Rechercher un stage", "search"),
                 page(nouvelle_offre, "nouvelle-offre", "Analyser une offre", "add_notes"),
                 page(assistant, "assistant", "Assistant", "forum")],
    "Se préparer": [page(analyse, "analyse", "Compatibilité", "target"),
                    page(ecarts, "ecarts", "Écarts de compétences", "difference"),
                    page(parcours, "parcours", "Parcours", "route"),
                    page(entretien, "entretien", "Simulateur d'entretien", "record_voice_over")],
    "Mon espace": [page(candidatures, "candidatures", "Candidatures", "outbox"),
                   page(profil, "profil", "Profil", "person"),
                   page(cv, "cv", "Analyse de CV", "description")],
    "Coulisses": [page(modeles, "modeles", "Modèles et données", "monitoring")],
}, expanded=True)

STATIC = Path(__file__).resolve().parent / "static"
st.logo(str(STATIC / "wordmark.svg"), size="large", icon_image=str(STATIC / "logo.svg"))
with st.sidebar:
    done, _ = state.completion(state.profile())
    st.html(f'<div class="sp-who"><b>{escape(state.profile()["name"] or "Nouveau profil")}</b>'
            f'<div class="sp-meter"><u style="width:{done}%"></u></div>Profil complété à {done} %</div>')
    if st.button("Se déconnecter", key="logout", width="stretch"):
        state.logout()

if message := st.session_state.pop("flash", None):
    st.toast(message, icon=":material/check_circle:")
nav.run()
theme.mobile_nav()

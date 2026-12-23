import re

import streamlit as st

from app import state
from app.ui.components import LOGO, runway
from recommendation import engine
from recommendation.matching import match


@st.cache_data
def _example() -> tuple[dict, object]:
    """Exemple réel : meilleure offre du catalogue pour le profil de démonstration."""
    scores = engine.score_all(state.DEMO)
    return engine.recommend(scores, 1)[0]


def render() -> None:
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        st.html(f'<div class="sp-pitch"><div class="sp-brand" style="color:#101828">{LOGO}StagePilot AI</div>'
                '<h1>Le stage qui vous correspond, et pourquoi.</h1><p>StagePilot compare votre profil à '
                f'{len(engine.catalog())} annonces réelles, explique chaque score et vous indique quoi apprendre '
                'pour être prêt.</p></div>')
        offer, m = _example()
        runway(offer, m)
        st.caption("Exemple calculé avec le profil de démonstration. La surface remplie correspond au score.")
    with right:
        st.html('<div style="height:3.2rem"></div>')
        if st.button("Explorer avec un profil de démonstration", type="primary", width="stretch", key="demo"):
            uid = state.db().create_demo_user(state.DEMO)
            state.login(uid)
        st.caption("Aucune inscription. Salma Idrissi est un personnage fictif.")
        login, signup = st.tabs(["Se connecter", "Créer un compte"])
        with login, st.form("login"):
            email = st.text_input("Adresse e-mail", autocomplete="email")
            password = st.text_input("Mot de passe", type="password", autocomplete="current-password")
            if st.form_submit_button("Se connecter", width="stretch"):
                user = state.db().authenticate(email, password)
                if user:
                    state.login(user)
                st.error("Adresse e-mail ou mot de passe incorrect.")
        with signup, st.form("signup"):
            name = st.text_input("Nom complet", autocomplete="name")
            email = st.text_input("Adresse e-mail", key="signup-email", autocomplete="email")
            password = st.text_input("Mot de passe (8 caractères minimum)", type="password", key="signup-password",
                                     autocomplete="new-password")
            if st.form_submit_button("Créer mon compte", width="stretch"):
                if not name.strip():
                    st.error("Indiquez votre nom.")
                elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                    st.error("Cette adresse e-mail n'est pas valide.")
                elif len(password) < 8:
                    st.error("Le mot de passe doit contenir au moins 8 caractères.")
                else:
                    try:
                        user = state.db().create_user(email, password)
                    except ValueError as e:
                        st.error(str(e))
                    else:
                        profile = state.db().get_profile(user)
                        profile["name"] = name.strip()
                        state.db().save_profile(user, profile)
                        state.login(user)

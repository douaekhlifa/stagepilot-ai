import streamlit as st

from app import state
from app.ui.components import header, offer_card, section
from recommendation.engine import build_offer


def render() -> None:
    header("Analyser une offre", "Collez une annonce trouvée ailleurs, en français ou en anglais. Elle est analysée comme "
                                 "les offres du catalogue : domaine, compétences, niveau et compatibilité.")
    with st.form("offer"):
        a, b = st.columns(2)
        title = a.text_input("Intitulé du stage *", placeholder="Ex. : Stage développeur web")
        company = b.text_input("Entreprise")
        location = a.text_input("Lieu", placeholder="Ex. : Casablanca")
        schedule = b.selectbox("Type", ["Stage", "Temps plein", "Temps partiel", "Autre"])
        description = st.text_area("Description complète *", height=240,
                                   placeholder="Missions, compétences demandées, durée, niveau d'études…")
        remote = st.checkbox("Stage à distance")
        if st.form_submit_button("Analyser l'offre", type="primary"):
            try:
                with st.spinner("Lecture de l'annonce…"):
                    offer = build_offer(title, company, location, description, remote, schedule)
                    oid = state.db().add_offer(state.uid(), offer)
            except ValueError as e:
                st.error(str(e))
            else:
                st.session_state.pop("custom", None)
                st.session_state.flash = f"L'annonce est analysée. Domaine détecté : {offer['domain']}."
                st.session_state.offer_id = oid
                if state.ready():
                    state.go("analyse")
                st.rerun()
    offers = state.custom_offers()
    if offers:
        section("Vos offres ajoutées")
        for o in offers:
            offer_card(o, state.match_for(o["id"]), f"c-{o['id']}")
            if st.button(f"Supprimer « {o['title']} »", key=f"del-{o['id']}", type="tertiary", icon=":material/delete:"):
                state.db().delete_offer(state.uid(), o["id"])
                st.session_state.pop("custom", None)
                if st.session_state.get("offer_id") == o["id"]:
                    st.session_state.pop("offer_id")
                st.session_state.flash = "L'offre est supprimée."
                st.rerun()

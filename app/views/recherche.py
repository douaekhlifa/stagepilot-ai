import streamlit as st

from app import state
from app.ui.components import header, offer_card
from preprocessing.skills import ALL_NAMES, SKILLS
from recommendation import engine
from recommendation.domains import DOMAINS

SORTS = ["Pertinence", "Compatibilité", "Plus récentes", "Entreprise (A–Z)"]
SIZE = 8


def render() -> None:
    header("Rechercher un stage", "Décrivez ce que vous cherchez en français : la recherche compare le sens de votre phrase "
                                  "à celui des annonces, rédigées en anglais.")
    query = st.text_input("Votre recherche", placeholder="Ex. : créer des sites web avec une petite équipe",
                          icon=":material/search:", key="q")
    with st.expander("Filtres", icon=":material/tune:", expanded=False):
        a, b, c = st.columns(3)
        domains = a.multiselect("Domaine", DOMAINS, key="f-domain", placeholder="Tous")
        skills = b.multiselect("Compétences requises", [s for s in ALL_NAMES if not SKILLS[s].is_soft], key="f-skill",
                               placeholder="Toutes")
        schedules = c.multiselect("Type de stage", ["Stage", "Temps plein", "Temps partiel", "Autre"], key="f-type",
                                  placeholder="Tous")
        location = a.text_input("Ville ou État", placeholder="Ex. : Boston, TX", key="f-loc")
        company = b.text_input("Entreprise", key="f-company")
        with c:
            remote = st.checkbox("À distance uniquement", key="f-remote")
            duration = st.checkbox("Durée précisée", key="f-duration")
            floor = st.slider("Compatibilité minimale", 0, 90, 0, 5, format="%d %%", key="f-floor",
                              disabled=not state.ready())
    found = engine.search(query, domains, location, skills, schedules, remote, company, duration)
    scores = state.scores()
    rows = [(i, r, scores.get(i)) for i, r in zip(found.id, found.relevance)]
    if scores and floor:
        rows = [x for x in rows if x[2].score >= floor]

    left, right = st.columns([2, 1], vertical_alignment="bottom")
    sort = right.selectbox("Trier par", SORTS if scores else [s for s in SORTS if s != "Compatibilité"],
                           index=0 if query or not scores else 1, key=f"sort-{bool(query)}-{bool(scores)}")
    left.markdown(f"**{len(rows)} offre{'s' if len(rows) > 1 else ''}**" + (" pour votre recherche" if query else ""))
    if sort == "Compatibilité":
        rows.sort(key=lambda x: (-x[2].score, -x[2].ranking, x[0]))
    elif sort == "Plus récentes":
        rows.sort(key=lambda x: state.offer(x[0])["published"], reverse=True)
    elif sort.startswith("Entreprise"):
        rows.sort(key=lambda x: state.offer(x[0])["company"].lower())

    if not rows:
        st.info("Aucune offre ne correspond à ces critères. Retirez un filtre ou reformulez votre recherche. Le catalogue "
                "couvre surtout les États-Unis : pour une annonce locale, utilisez « Analyser une offre ».")
        if st.button("Analyser une offre", type="primary"):
            state.go("nouvelle-offre")
        return
    # Retour à la première page dès que les critères changent
    signature = str((query, domains, skills, schedules, location, company, remote, duration, floor, sort))
    if st.session_state.get("search-signature") != signature:
        st.session_state["search-signature"], st.session_state["page"] = signature, 1
    pages = -(-len(rows) // SIZE)
    current = min(st.session_state.get("page", 1), pages)
    for oid, _, m in rows[(current - 1) * SIZE: current * SIZE]:
        offer_card(state.offer(oid), m, f"s-{oid}")
    if pages > 1:
        with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
            if st.button("Précédent", disabled=current == 1, key="prev"):
                st.session_state["page"] = current - 1
                st.rerun()
            st.markdown(f"Page {current} sur {pages}", width="content")
            if st.button("Suivant", disabled=current == pages, key="next"):
                st.session_state["page"] = current + 1
                st.rerun()

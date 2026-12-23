import streamlit as st

from app import state
from app.ui.components import gap_table, header, need_profile, pick_offer, section, stats
from preprocessing.skills import SKILLS
from recommendation.matching import pct
from recommendation.roadmap import build_roadmap


def render() -> None:
    header("Écarts de compétences", "Ce que l'offre demande, ce que vous savez déjà faire et ce qu'il reste à acquérir.")
    if need_profile():
        return
    offer = pick_offer("ecarts")
    if not offer:
        return
    m, p = state.match_for(offer["id"]), state.profile()
    hard = [s for s in m.skills if not SKILLS[s.name].is_soft]
    count = lambda status: sum(s.status == status for s in hard)
    stats([(str(count("acquired")), "compétences techniques acquises"), (str(count("improve")), "à renforcer"),
           (str(count("missing")), "manquantes"), (f"{pct(m.parts['skills'] or 0)}", "des compétences pondérées sont couvertes")])
    section("Compétences techniques", "Le trait vertical marque le niveau intermédiaire, attendu pour un stage.")
    gap_table(m, p["skills"])
    section("Savoir-être")
    gap_table(m, p["skills"], soft=True)

    steps = [s for s in build_roadmap(m, p["skills"]) if not s["soft"]]
    if steps:
        section("Où agir en premier", "Classé selon les points que chaque compétence ajouterait à votre score.")
        for s in steps[:3]:
            with st.container(border=True, key=f"card-{s['skill']}"):
                st.markdown(f"**{s['skill']}** · +{s['gain']:.0f} points estimés")
                st.markdown(f"{s['why']} {s['start']}")
                st.markdown(f"[{s['resource']}]({s['url']})")
        if st.button("Construire mon parcours", type="primary"):
            state.go("parcours")
    else:
        st.success("Vous couvrez toutes les compétences techniques repérées dans cette annonce.")

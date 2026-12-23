import streamlit as st

from app import state
from app.ui.components import header, need_profile, pick_offer, section
from recommendation.roadmap import build_roadmap


def render() -> None:
    header("Parcours d'apprentissage", "Un plan construit à partir des écarts entre votre profil et le stage choisi.")
    if need_profile():
        return
    offer = pick_offer("parcours")
    if not offer:
        return
    p = state.profile()
    steps = build_roadmap(state.match_for(offer["id"]), p["skills"])
    if not steps:
        st.success("Aucun écart repéré pour cette offre. Passez à la préparation de l'entretien.")
        if st.button("Préparer l'entretien", type="primary"):
            state.go("entretien")
        return
    done = state.db().steps(state.uid(), offer["id"])
    finished = [s for s in steps if done.get(s["skill"])]
    left = sum(s["hours"] for s in steps if s not in finished)
    pace = st.slider("Heures disponibles par semaine", 2, 25, 8, key="pace")
    st.progress(len(finished) / len(steps),
                f"{len(finished)} étape{'s' if len(finished) > 1 else ''} sur {len(steps)} terminée"
                f"{'s' if len(finished) > 1 else ''}, environ {left} h restantes, soit {max(1, -(-left // pace)) if left else 0} "
                f"semaine(s) à ce rythme")
    st.caption("Les durées sont des ordres de grandeur pour atteindre un niveau intermédiaire.")
    for priority in ("Haute", "Moyenne", "Complémentaire"):
        group = [s for s in steps if s["priority"] == priority]
        if not group:
            continue
        section(f"Priorité {priority.lower()}")
        for s in group:
            with st.container(border=True, key=f"card-{s['skill']}"):
                a, b = st.columns([3, 1.1], vertical_alignment="top")
                with a:
                    st.markdown(f"**{s['skill']}** · environ {s['hours']} h"
                                + (f" · +{s['gain']:.0f} points estimés" if s["gain"] >= 0.5 else ""))
                    st.markdown(f"{s['why']} {s['start']}")
                    st.markdown(f"**Objectif.** {s['objective']}  \n**Mise en pratique.** {s['practice']}.  \n"
                                f"**Ressource.** [{s['resource']}]({s['url']})")
                with b:
                    value = st.checkbox("Étape terminée", value=done.get(s["skill"], False),
                                        key=f"step-{offer['id']}-{s['skill']}")
                    if value != done.get(s["skill"], False):
                        state.db().set_step(state.uid(), offer["id"], s["skill"], value)
                        st.rerun()
                    if value and p["skills"].get(s["skill"], 0) < 2:
                        if st.button("Ajouter à mon profil", key=f"add-{offer['id']}-{s['skill']}"):
                            state.save_profile({**p, "skills": {**p["skills"], s["skill"]: 2}})
                            st.session_state.flash = f"{s['skill']} est ajoutée à votre profil, niveau intermédiaire."
                            st.rerun()

import streamlit as st

from app import state
from app.ui.components import bullets, header, need_profile, pick_offer, read_offer, runway, section
from cv_analyzer.feedback import review_cv
from preprocessing.skills import SKILLS
from recommendation.matching import LABELS, RANKING, TRUST, match, pct


def _cv_block(offer: dict) -> None:
    cv = st.session_state.get("cv")
    section("Votre CV face à cette offre")
    if not cv:
        st.markdown("Importez votre CV pour vérifier que les compétences demandées y figurent réellement.")
        if st.button("Importer mon CV", key="to-cv"):
            state.go("cv")
        return
    wanted = [s for s in offer["skill_counts"] if not SKILLS[s].is_soft]
    present = [s for s in wanted if s in cv["skills"]]
    forgotten = [s for s in wanted if s not in cv["skills"] and s in state.profile()["skills"]]
    absent = [s for s in wanted if s not in cv["skills"] and s not in state.profile()["skills"]]
    lines = [f"Votre CV cite {len(present)} des {len(wanted)} compétences techniques de l'annonce"
             + (f" : {', '.join(present)}." if present else ".")]
    if lines:
        bullets(lines)
    todo = []
    if forgotten:
        todo.append(f"Ces compétences sont dans votre profil mais pas dans votre CV : {', '.join(forgotten)}. Ajoutez-les.")
    if absent:
        todo.append(f"Ces compétences manquent partout : {', '.join(absent[:6])}. Ne les ajoutez au CV qu'après les avoir pratiquées.")
    weak = next((c for c in review_cv(cv)["criteria"] if not c["ok"]), None)
    if weak:
        todo.append(weak["advice"])
    if todo:
        bullets(todo, "warn")


def render() -> None:
    header("Compatibilité", "Chaque segment représente un critère. Sa largeur est son poids, sa partie remplie est votre résultat.")
    if need_profile():
        return
    offer = pick_offer("analyse")
    if not offer:
        return
    m = state.match_for(offer["id"])
    runway(offer, m)
    a, b = st.columns(2, gap="large")
    with a:
        section("Pourquoi cette offre vous correspond")
        if m.reasons:
            bullets(m.reasons)
        else:
            st.markdown("Aucun point fort net n'a été repéré pour cette offre.")
    with b:
        section("Ce qui peut vous freiner")
        if m.warnings:
            bullets(m.warnings, "warn")
        else:
            st.markdown("Aucun frein repéré.")
    with st.container(horizontal=True):
        if st.button("Voir les écarts", type="primary", key="to-gap"):
            state.go("ecarts")
        if st.button("Préparer l'entretien", key="to-interview"):
            state.go("entretien")
        saved = offer["id"] in state.applied_ids()
        if st.button("Déjà suivie" if saved else "Ajouter au suivi", key="track", disabled=saved):
            state.track(offer)
        if st.button("Lire l'annonce", key="read"):
            read_offer(offer)
    _cv_block(offer)

    section("Et si vous progressiez ?", "Simulez l'acquisition de compétences au niveau intermédiaire et observez le nouveau score.")
    options = [s.name for s in m.skills if s.status != "acquired"]
    if options:
        chosen = st.pills("Compétences à simuler", options, selection_mode="multi", key=f"sim-{offer['id']}",
                          label_visibility="collapsed")
        if chosen:
            p = state.profile()
            after = match({**p, "skills": {**p["skills"], **{s: 2 for s in chosen}}}, offer, m.semantic)
            st.metric("Score simulé", f"{after.score} %", f"{after.score - m.score:+d} points")
    else:
        st.markdown("Vous couvrez déjà toutes les compétences repérées.")

    with st.expander("Comment ces chiffres sont calculés"):
        probs = sorted(offer["domain_probs"].items(), key=lambda kv: -kv[1])[:3]
        st.markdown(
            "**1. Classification par Deep Learning.** Domaine prédit : "
            + ", ".join(f"{d} ({pct(p)})" for d, p in probs) + ".\n\n"
            f"**2. Similarité sémantique.** {pct(m.semantic)} sur l'échelle relative du catalogue "
            "(0 % : offre médiane, 100 % : offres les plus proches de votre profil).\n\n"
            "**3. Compatibilité.** " + ", ".join(f"{LABELS[k]} {pct(m.parts[k])} × {pct(w)}" for k, w in m.weights.items())
            + f" = **{m.score} %**.\n\n"
            f"**4. Classement final.** {pct(RANKING['compatibility'])} compatibilité + {pct(RANKING['semantic'])} similarité + "
            f"{pct(RANKING['domain'])} domaine visé, multipliés par un coefficient de fiabilité ({pct(TRUST[m.confidence])}) = {pct(m.ranking)}. Il sert à ordonner les recommandations.")

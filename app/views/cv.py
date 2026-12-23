import streamlit as st

from app import state
from app.ui.components import bullets, header, section, stats
from cv_analyzer.extractor import CVError, analyze_pdf
from cv_analyzer.feedback import review_cv
from preprocessing.skills import SKILLS
from recommendation.domains import LEVELS, guess_specialty


def _merge(cv: dict) -> None:
    p = state.profile()
    unique = lambda a, b: list(dict.fromkeys([*a, *b]))
    level = cv["level"] if cv["level"] in LEVELS else p["level"]
    state.save_profile({**p, "name": p["name"] or cv["name"], "level": level,
                        "specialty": p["specialty"] or guess_specialty(" ".join(cv["education"])) or "",
                        "skills": {**{s: 2 for s in cv["skills"]}, **p["skills"]},
                        "languages": p["languages"] or cv["languages"],
                        "experiences": unique(p["experiences"], cv["experiences"]),
                        "projects": unique(p["projects"], cv["projects"]),
                        "objective": p["objective"] or cv["summary"][:500]})
    st.session_state.pop("p-skills", None)
    st.session_state.flash = "Votre profil est enrichi avec les informations du CV."


def render() -> None:
    header("Analyse de CV", "Importez votre CV en PDF. StagePilot en extrait les informations, l'évalue et complète votre profil.")
    file = st.file_uploader("CV au format PDF, 10 Mo maximum", type=["pdf"])
    if file and st.session_state.get("cv-file") != file.file_id:
        st.session_state["cv-file"] = file.file_id
        st.session_state.pop("cv", None)
        try:
            with st.spinner("Lecture du CV…"):
                st.session_state.cv = analyze_pdf(file.getvalue())
            st.session_state.pop("cv-error", None)
        except CVError as e:
            st.session_state["cv-error"] = str(e)
    if file and st.session_state.get("cv-error"):
        st.error(st.session_state["cv-error"])
    cv = st.session_state.get("cv")
    if not cv:
        st.caption("Le fichier est lu en mémoire et n'est pas conservé. Seules les informations que vous ajoutez au profil sont enregistrées.")
        return
    r = review_cv(cv)
    tech = [s for s in cv["skills"] if not SKILLS[s].is_soft]
    stats([(f"{r['score']}/100", "évaluation du CV"), (str(len(tech)), "compétences techniques repérées"),
           (str(len(cv["experiences"])), "expérience(s) repérée(s)"), (str(len(cv["projects"])), "projet(s) repéré(s)")])
    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("Enrichir mon profil", type="primary"):
            _merge(cv)
            st.rerun()
        if st.button("Comparer à un stage"):
            state.go("analyse")
    a, b = st.columns(2, gap="large")
    with a:
        section("Informations extraites", "Vérifiez-les avant de les ajouter : l'extraction dépend de la mise en page.")
        for label, value in (("Nom", cv["name"]), ("E-mail", cv["email"]), ("Téléphone", cv["phone"]),
                             ("Niveau", cv["level"]), ("Langues", ", ".join(cv["languages"])),
                             ("Compétences", ", ".join(cv["skills"]))):
            st.markdown(f"**{label}** : {value or 'non détecté'}")
        for label, key in (("Formation", "education"), ("Expériences", "experiences"), ("Projets", "projects")):
            with st.expander(f"{label} ({len(cv[key])})"):
                for item in cv[key] or ["Aucun élément détecté."]:
                    st.text(item)
    with b:
        section("Évaluation détaillée", r["length_note"])
        for c in r["criteria"]:
            st.progress(c["points"] / c["max"], f"{c['label']} : {c['points']}/{c['max']}")
        todo = [c["advice"] for c in r["criteria"] if not c["ok"]]
        if todo:
            section("À améliorer")
            bullets(todo, "warn")
        else:
            st.success("Votre CV satisfait tous les critères de la grille.")

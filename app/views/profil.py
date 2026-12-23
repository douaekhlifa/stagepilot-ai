import streamlit as st

from app import state
from app.ui.components import header, section
from preprocessing.skills import ALL_NAMES
from recommendation.domains import DOMAINS, LEVELS, SPECIALTIES
from recommendation.matching import LEVEL_NAMES


def _lines(text: str) -> list[str]:
    return [l.strip() for l in text.splitlines() if l.strip()]


def render() -> None:
    p = state.profile()
    header("Profil", "Ces informations servent à calculer votre compatibilité. Vous pouvez les modifier à tout moment.")
    done, missing = state.completion(p)
    st.progress(done / 100, f"Profil complété à {done} %" + (f". Il manque {', '.join(missing)}." if missing else "."))
    section("Compétences", "Choisissez vos compétences, puis indiquez honnêtement votre niveau.")
    chosen = st.multiselect("Compétences", ALL_NAMES, default=list(p["skills"]), key="p-skills",
                            placeholder="Python, Excel, communication…")
    with st.form("profile-form"):
        levels = {}
        if chosen:
            cols = st.columns(3)
            for i, s in enumerate(chosen):
                levels[s] = cols[i % 3].select_slider(s, [1, 2, 3], value=p["skills"].get(s, 2),
                                                      format_func=LEVEL_NAMES.get, key=f"lvl-{s}")
        section("Formation")
        a, b = st.columns(2)
        name = a.text_input("Nom complet *", p["name"])
        options = ["", *SPECIALTIES]
        specialty = b.selectbox("Spécialité *", options, options.index(p["specialty"]) if p["specialty"] in options else 0,
                                format_func=lambda s: s or "Choisir")
        level = a.selectbox("Niveau d'études", LEVELS, LEVELS.index(p["level"]) if p["level"] in LEVELS else 2)
        school = b.text_input("Établissement", p["school"])
        languages = st.text_input("Langues, séparées par des virgules", ", ".join(p["languages"]))
        section("Expériences et projets", "Une entrée par ligne. Citez les outils utilisés : ils comptent dans le score.")
        experiences = st.text_area("Expériences", "\n".join(p["experiences"]), height=90)
        projects = st.text_area("Projets académiques ou personnels", "\n".join(p["projects"]), height=110)
        section("Ce que vous cherchez")
        a, b = st.columns(2)
        domains = a.multiselect("Domaines visés", DOMAINS, p["domains"], placeholder="Choisir")
        types = b.multiselect("Types de stage", ["Stage", "Temps plein", "Temps partiel", "Autre"], p["internship_types"],
                              placeholder="Choisir")
        city = a.text_input("Votre ville", p["city"])
        locations = b.text_input("Lieux souhaités, séparés par des virgules", ", ".join(p["locations"]))
        remote = a.checkbox("J'accepte un stage à distance", p["remote_ok"])
        relocate = b.checkbox("Je suis prêt(e) à changer de ville ou de pays", p["relocate"])
        objective = st.text_area("Objectif professionnel", p["objective"], height=90, max_chars=500)
        if st.form_submit_button("Enregistrer mon profil", type="primary"):
            if not name.strip() or not specialty:
                st.error("Le nom et la spécialité sont obligatoires.")
            elif not levels:
                st.error("Ajoutez au moins une compétence.")
            else:
                split = lambda t: [x.strip() for x in t.split(",") if x.strip()]
                state.save_profile({**p, "name": name.strip(), "specialty": specialty, "level": level, "school": school.strip(),
                                    "skills": levels, "languages": split(languages), "experiences": _lines(experiences),
                                    "projects": _lines(projects), "domains": domains, "internship_types": types,
                                    "city": city.strip(), "locations": split(locations), "remote_ok": remote,
                                    "relocate": relocate, "objective": objective.strip()})
                st.session_state.flash = "Votre profil est enregistré et vos scores sont recalculés."
                st.rerun()
    with st.expander("Supprimer mon compte"):
        st.markdown("Votre profil, vos candidatures et vos conversations seront effacés définitivement.")
        sure = st.checkbox("Je confirme la suppression", key="del-sure")
        if st.button("Supprimer mon compte", disabled=not sure):
            state.db().delete_user(state.uid())
            state.logout()

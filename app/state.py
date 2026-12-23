"""Session : utilisateur connecté, profil, scores et navigation."""
from __future__ import annotations

import json

import streamlit as st

from database.db import Database
from recommendation import engine
from recommendation.matching import Match, match, profile_text

PAGES: dict[str, object] = {}

DEMO = {
    "name": "Salma Idrissi", "level": "Bac+2", "specialty": "Informatique décisionnelle / Data / IA",
    "school": "École Supérieure de Technologie (exemple)", "city": "Tétouan",
    "skills": {"Python": 2, "SQL": 2, "HTML": 2, "CSS": 2, "JavaScript": 1, "Pandas": 2, "Excel": 3, "Power BI": 1,
               "Machine Learning": 1, "Git": 2, "Communication": 2, "Travail en équipe": 3},
    "languages": ["Arabe (maternelle)", "Français (C1)", "Anglais (B2)"],
    "experiences": ["Stage d'observation d'un mois, service informatique : support informatique et tableaux de bord Excel"],
    "projects": ["Analyse de ventes avec Python, Pandas et SQL", "Site web de gestion de bibliothèque en HTML, CSS et JavaScript"],
    "domains": ["Data & IA", "Développement logiciel"], "locations": [], "remote_ok": True, "relocate": True,
    "internship_types": ["Stage", "Temps plein"],
    "objective": "Trouver un stage pour appliquer l'analyse de données et le machine learning à des problèmes concrets.",
}


@st.cache_resource
def db() -> Database:
    return Database()


@st.cache_resource(show_spinner="Chargement du catalogue et des modèles…")
def warm() -> int:
    from recommendation.embeddings import encode
    engine.by_id(), engine.vectors(), encode(["démarrage"])
    return len(engine.catalog())


def uid() -> int:
    return st.session_state.user_id


def login(user_id: int) -> None:
    st.session_state.clear()
    st.session_state.user_id = user_id
    st.rerun()


def logout() -> None:
    st.session_state.clear()
    st.rerun()


def go(page: str) -> None:
    st.switch_page(PAGES[page])


def open_offer(oid: str, page: str = "analyse") -> None:
    st.session_state.offer_id = oid
    go(page)


def profile() -> dict:
    if "profile" not in st.session_state:
        st.session_state.profile = db().get_profile(uid())
    return st.session_state.profile


def save_profile(data: dict) -> None:
    db().save_profile(uid(), data)
    st.session_state.profile = data
    st.session_state.pop("scores", None)


def ready() -> bool:
    return engine.has_profile(profile())


def scores() -> dict[str, Match]:
    if not ready():
        return {}
    signature = json.dumps(profile(), sort_keys=True, ensure_ascii=False)
    cached = st.session_state.get("scores")
    if not cached or cached[0] != signature:
        with st.spinner("Comparaison de votre profil avec les offres…"):
            cached = (signature, engine.score_all(profile()))
        st.session_state.scores = cached
    return cached[1]


def custom_offers() -> list[dict]:
    if "custom" not in st.session_state:
        st.session_state.custom = db().offers(uid())
    return st.session_state.custom


def offer(oid: str | None) -> dict | None:
    return engine.by_id().get(oid) or next((o for o in custom_offers() if o["id"] == oid), None)


def match_for(oid: str) -> Match | None:
    if not ready():
        return None
    found = scores().get(oid)
    if found:
        return found
    o = offer(oid)
    if not o:
        return None
    cache = st.session_state.setdefault("custom_scores", {})
    key = (oid, json.dumps(profile(), sort_keys=True))
    if key not in cache:
        cache[key] = match(profile(), o, engine.similarity_to(profile(), f"{o['title']}. {o['description']}"))
    return cache[key]


def applications() -> list[dict]:
    return db().applications(uid())


def applied_ids() -> set[str]:
    return {a["offer_id"] for a in applications() if a["offer_id"]}


def track(o: dict) -> None:
    try:
        db().add_application(uid(), o["title"], o["company"], o["id"])
        st.session_state.flash = f"« {o['title']} » est ajoutée à vos candidatures, avec le statut Brouillon."
    except ValueError as e:
        st.session_state.flash = str(e)
    st.rerun()


def shortlist() -> list[str]:
    """Offre ouverte, puis offres ajoutées, candidatures et dix recommandations, sans doublon."""
    ids = [st.session_state.get("offer_id")] + [o["id"] for o in custom_offers()] + \
          [a["offer_id"] for a in applications()]
    if ready():
        ids += [o["id"] for o, _ in engine.recommend(scores(), 10)]
    return [i for i in dict.fromkeys(ids) if i and offer(i)]


def completion(p: dict) -> tuple[int, list[str]]:
    checks = [("votre nom", p["name"], 10), ("votre spécialité", p["specialty"], 20),
              ("au moins cinq compétences", len(p["skills"]) >= 5, 25), ("vos domaines visés", p["domains"], 15),
              ("un projet ou une expérience", p["projects"] or p["experiences"], 15),
              ("vos langues", p["languages"], 5), ("votre objectif", p["objective"], 10)]
    return sum(w for _, ok, w in checks if ok), [label for label, ok, _ in checks if not ok]

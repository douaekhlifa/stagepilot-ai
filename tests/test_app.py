"""Parcours complets dans l'interface (streamlit.testing), avec les vrais modèles et le vrai catalogue."""
import pytest
from streamlit.testing.v1 import AppTest

from app.state import DEMO
from tests.make_cv import cv_pdf

PAGES = ["accueil", "recherche", "nouvelle_offre", "assistant", "analyse", "ecarts", "parcours", "entretien",
         "candidatures", "profil", "cv", "modeles"]
SCRIPT = """
import streamlit as st
from app import state
from app.views import {page}
from app.views import accueil, analyse, assistant, candidatures, cv, ecarts, entretien, modeles, nouvelle_offre, parcours, profil, recherche
def _go(page): st.session_state["went"] = page
state.go = _go
{page}.render()
"""


@pytest.fixture()
def db(tmp_path, monkeypatch):
    import streamlit as st
    monkeypatch.setenv("STAGEPILOT_DB", str(tmp_path / "app.db"))
    st.cache_resource.clear()
    from database.db import Database
    return Database()


def run(page, db, profile=DEMO, user=None):
    at = AppTest.from_string(SCRIPT.format(page=page), default_timeout=120)
    at.session_state["user_id"] = user or db.create_demo_user(profile)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, db):
    run(page, db)


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_profile(page, db):
    from database.db import EMPTY_PROFILE
    run(page, db, EMPTY_PROFILE)


def test_entry_point_and_demo(db):
    at = AppTest.from_file("../app/main.py", default_timeout=120).run()
    assert not at.exception
    click(at, "Explorer avec un profil de démonstration")
    assert at.session_state["user_id"]


def test_signup_validation(db):
    at = AppTest.from_file("../app/main.py", default_timeout=120).run()
    at.text_input[2].set_value("Test")
    at.text_input[3].set_value("pas-un-email")
    at.text_input[4].set_value("motdepasse")
    click(at, "Créer mon compte")
    assert "e-mail" in at.error[0].value


def test_search_filters_and_track(db):
    user = db.create_demo_user(DEMO)
    at = run("recherche", db, user=user)
    at.text_input(key="q").set_value("comptabilité et audit").run()
    assert not at.exception and "offre" in at.markdown[0].value
    click(at, "Ajouter au suivi")
    assert len(db.applications(user)) == 1
    at.text_input(key="q").set_value("").run()
    at.text_input(key="f-company").set_value("entreprise-inexistante").run()
    assert "Aucune offre" in at.info[0].value


def test_custom_offer_french(db):
    user = db.create_demo_user(DEMO)
    at = run("nouvelle_offre", db, user=user)
    click(at, "Analyser l'offre")
    assert at.error
    at.text_input[0].set_value("Stage développeur web")
    at.text_input[2].set_value("Tétouan")
    at.text_area[0].set_value("Nous recherchons un stagiaire pour développer une application web avec Angular, TypeScript et "
                              "Node.js. Vous participerez à la conception des API REST et aux tests. Durée du stage : 3 mois. HTML et CSS requis.")
    click(at, "Analyser l'offre")
    offer = db.offers(user)[0]
    assert offer["domain"] == "Développement logiciel" and offer["duration"] == "3 mois"
    assert {"Angular", "TypeScript", "Node.js"} <= set(offer["skill_counts"])


def test_interview_flow(db):
    user = db.create_demo_user(DEMO)
    at = click(run("entretien", db, user=user), "Commencer l'entretien")
    at.text_area[0].set_value("Je suis étudiante en intelligence artificielle. Dans mon projet, j'ai analysé des ventes avec Python "
                              "et SQL, ce qui a permis de réduire le temps de rapport de 30 %. Ce stage correspond à mon objectif.")
    click(at, "Évaluer ma réponse")
    assert at.metric[0].value.endswith("/100")
    click(at, "Question suivante")
    for _ in range(5):
        click(at, "Passer la question")
    assert len(db.interviews(user)) == 1


def test_applications_flow(db):
    user = db.create_demo_user(DEMO)
    db.add_application(user, "Stage data", "ACME")
    at = run("candidatures", db, user=user)
    at.selectbox(key="st-1").set_value("Envoyée")
    click(at, "Enregistrer")
    assert db.applications(user)[0]["status"] == "Envoyée"


def test_assistant_flow(db):
    user = db.create_demo_user(DEMO)
    at = run("assistant", db, user=user)
    click(at, "Recommande-moi un stage")
    messages = db.messages(user)
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["meta"]["intent"] == "recommandations" and messages[1]["meta"]["offers"]


def test_profile_and_cv(db):
    from cv_analyzer.extractor import analyze_pdf
    user = db.create_user("cv@test.fr", "motdepasse")
    at = AppTest.from_string(SCRIPT.format(page="cv"), default_timeout=120)
    at.session_state["user_id"] = user
    at.session_state["cv"] = analyze_pdf(cv_pdf())
    at.run()
    click(at, "Enrichir mon profil")
    p = db.get_profile(user)
    assert p["name"] == "Salma Idrissi" and "Python" in p["skills"] and p["specialty"]
    at = run("profil", db, user=user)
    click(at, "Enregistrer mon profil")
    assert db.get_profile(user)["skills"]


def test_roadmap_progress(db):
    user = db.create_demo_user(DEMO)
    at = run("parcours", db, user=user)
    at.checkbox[0].check().run()
    assert not at.exception
    offer = at.session_state["offer_id"] if "offer_id" in at.session_state else None
    assert any(b.label == "Ajouter à mon profil" for b in at.button)

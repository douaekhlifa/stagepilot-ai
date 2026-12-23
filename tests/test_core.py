"""Tests des modules sans modèle : NLP, compétences, CV, base de données, score."""
import numpy as np
import pytest

from cv_analyzer.extractor import CVError, analyze_pdf, read_pdf
from cv_analyzer.feedback import review_cv
from data.build_dataset import duration, min_years
from database.db import Database
from preprocessing.labeling import is_internship, label_title, mask_title
from preprocessing.skills import SKILLS, extract_skills
from preprocessing.text import Vocabulary, clean_text, pad_sequences, tokenize
from recommendation.matching import WEIGHTS, match
from recommendation.roadmap import RESOURCES, build_roadmap, resource
from tests.make_cv import cv_pdf, two_columns

OFFER = {"id": "x", "title": "Stage développeur web", "company": "ACME", "location": "Paris", "remote": False,
         "domain": "Développement logiciel", "domain_probs": {"Développement logiciel": 1.0}, "schedule": "Stage",
         "min_years": 1, "skill_counts": {s: 1 for s in ["HTML", "CSS", "JavaScript", "Angular", "TypeScript", "Node.js"]}}
PROFILE = {"level": "Bac+2", "specialty": "Génie informatique / Développement", "domains": ["Développement logiciel"],
           "skills": {s: 2 for s in ["HTML", "CSS", "JavaScript", "Python"]}, "projects": ["Site en HTML et CSS"],
           "experiences": [], "locations": ["Paris"], "remote_ok": True, "relocate": False, "internship_types": ["Stage"]}


def test_text_pipeline():
    assert clean_text("<p>Salut&nbsp;!</p> https://a.b c@d.fr") == "Salut !"
    assert tokenize("Développeur C++ / C# et Node.js, 12 mois") == ["developpeur", "c++", "c#", "et", "node.js", "<num>", "mois"]
    vocab = Vocabulary.build([["a", "b", "a"], ["a", "c"]], min_freq=1)
    assert vocab.encode(["a", "zzz"], 5) == [2, 1]
    x, n = pad_sequences([[5, 6], []], 4)
    assert x.tolist() == [[5, 6, 0, 0], [0, 0, 0, 0]] and n.tolist() == [2, 1]


@pytest.mark.parametrize("text,expected,absent", [
    ("Python et R requis", {"Python", "R"}, set()), ("notre équipe R&D", set(), {"R"}),
    ("Java", {"Java"}, {"JavaScript"}), ("React Native", {"Développement mobile"}, {"React"}),
    ("excel in your role", set(), {"Excel"}), ("ASP.NET et C#", {".NET", "C#"}, {"C"}),
    ("gestion de projet, réseaux sociaux", {"Gestion de projet", "Réseaux sociaux"}, {"Réseaux"})])
def test_skills(text, expected, absent):
    found = set(extract_skills(text))
    assert expected <= found and not absent & found


def test_skill_table_is_consistent():
    assert all(r in SKILLS for s in SKILLS.values() for r in s.related)
    assert set(RESOURCES) <= set(SKILLS)
    assert all(resource(s)[1].startswith("https://") for s in SKILLS)


def test_labels():
    assert label_title("Data Scientist") == "Data & IA"
    assert label_title("Software Engineering Intern") == "Développement logiciel"
    assert label_title("Sales Associate $18/hr") == "Commerce & vente"
    assert label_title("Marketing and Finance Assistant") is None
    assert is_internship("Marketing Intern", "Full-time") and not is_internship("Internship Program Manager", "Full-time")
    assert not is_internship("International Sales", "Full-time")
    assert "data analyst" not in mask_title("We need a Data Analyst now", "Data Analyst (Remote)").lower()


@pytest.mark.parametrize("text,expected", [("This 10-week internship", "10 semaines"), ("a 3 to 6 month program", "3 à 6 mois"),
                                           ("Durée non citée", None), ("founded 3 months ago", None), ("Durée du stage : 3 mois", "3 mois"),
                                           ("un stage de deux mois", "2 mois"), ("CDI depuis 3 mois", None)])
def test_duration(text, expected):
    assert duration(text)[0] == expected


def test_min_years():
    assert min_years("Pursuing a Bachelor's degree") == 1 and min_years("PhD students only") == 5 and min_years("Hi") is None and min_years("Niveau Bac+5 demandé") == 4


def test_match_is_deterministic_and_explained():
    m = match(PROFILE, OFFER, 0.5)
    assert m == match(PROFILE, OFFER, 0.5)
    assert abs(sum(m.weights.values()) - 1) < 1e-9 and abs(sum(WEIGHTS.values()) - 1) < 1e-9
    assert m.score == round(100 * sum(m.weights[k] * m.parts[k] for k in m.weights))
    assert set(m.names("acquired")) == {"HTML", "CSS", "JavaScript"} and m.names("missing") == ["Angular"]
    assert set(m.names("improve")) == {"TypeScript", "Node.js"}


def test_score_moves_in_the_right_direction():
    base = match(PROFILE, OFFER).score
    assert match({**PROFILE, "skills": {**PROFILE["skills"], "Angular": 3}}, OFFER).score > base
    assert match({**PROFILE, "specialty": "Droit"}, OFFER).score < base
    assert match({**PROFILE, "locations": []}, OFFER).score < base
    assert match(PROFILE, {**OFFER, "min_years": 5}).score < base


def test_missing_information_is_reweighted():
    m = match(PROFILE, {**OFFER, "skill_counts": {}, "location": ""})
    assert m.parts["skills"] == 0.5 and "location" not in m.weights and m.confidence == "faible"
    assert 0 <= match({"skills": {}}, {**OFFER, "skill_counts": {}, "location": ""}).score <= 100


def test_roadmap_gain_is_real():
    m = match(PROFILE, OFFER)
    step = build_roadmap(m, PROFILE["skills"])[0]
    after = match({**PROFILE, "skills": {**PROFILE["skills"], step["skill"]: 2}}, OFFER)
    exact = lambda x: 100 * x.weights["skills"] * x.parts["skills"]
    assert step["skill"] == "Angular" and exact(after) - exact(m) >= step["gain"] - 0.1


def test_cv():
    cv = analyze_pdf(cv_pdf())
    assert cv["name"] == "Salma Idrissi" and cv["email"] == "salma.idrissi@example.com" and "212" in cv["phone"]
    assert cv["level"] == "Bac+2" and {"Python", "SQL", "Power BI"} <= set(cv["skills"])
    assert len(cv["projects"]) == 2 and len(cv["experiences"]) == 1 and len(cv["languages"]) == 3
    assert "(cid:" not in str(cv) and "Automatisé un rapport" in cv["experiences"][0]
    assert review_cv(cv)["score"] >= 80


def test_cv_two_columns():
    cv = analyze_pdf(two_columns())
    assert cv["name"] == "Yassine Alami" and len(cv["projects"]) == 2 and cv["level"] == "Bac+3"
    assert cv["languages"] == ["Français (C1)", "Anglais (B2)"]


@pytest.mark.parametrize("data,message", [(b"", "vide"), (b"hello", "PDF valide"), (b"%PDF-1.4 broken", "illisible"),
                                          (cv_pdf([]), "scannée")])
def test_cv_errors(data, message):
    with pytest.raises(CVError, match=message):
        read_pdf(data)


def test_database(tmp_path):
    db = Database(tmp_path / "t.db")
    a, b = db.create_user("A@x.fr", "motdepasse"), db.create_user("b@x.fr", "motdepasse")
    assert db.authenticate("a@x.fr", "motdepasse") == a and db.authenticate("a@x.fr", "non") is None
    with pytest.raises(ValueError):
        db.create_user("a@x.fr", "autre")
    db.save_profile(a, {"name": "Été"})
    assert db.get_profile(a)["name"] == "Été" and db.get_profile(b)["name"] == ""
    app = db.add_application(a, "Stage", "ACME", "o1")
    with pytest.raises(ValueError):
        db.add_application(a, "Stage", "ACME", "o1")
    with pytest.raises(ValueError):
        db.update_application(b, app, "Envoyée", "")
    db.update_application(a, app, "Envoyée", "ok")
    assert [e["status"] for e in db.application_events(a)] == ["Envoyée", "Brouillon"] and db.applications(b) == []
    db.set_step(a, "o1", "SQL", True)
    assert db.steps(a, "o1") == {"SQL": True}
    db.delete_user(a)
    assert db.applications(a) == [] and db.steps(a, "o1") == {}

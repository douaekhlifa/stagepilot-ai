"""Tests des modèles entraînés, de la recherche et du chatbot."""
import json

import numpy as np
import pytest

from chatbot.assistant import Assistant, classify
from chatbot.intents import test_examples as held_out
from chatbot.intents import prepare, train_examples
from chatbot.interview import TECH, build_questions, evaluate
from app.state import DEMO
from models.inference import REPORTS, domain_model, intent_model
from models.selection import classify_domain, reports, selected
from preprocessing.skills import SKILLS
from recommendation import engine
from recommendation.domains import DOMAINS


@pytest.fixture(scope="module")
def scores():
    return engine.score_all(DEMO)


def test_saved_domain_model_predicts():
    text = "You will build financial statements, reconcile ledgers and support the audit of accounts payable."
    p = domain_model("bilstm").predict([text])[0]
    assert p.shape == (12,) and abs(p.sum() - 1) < 1e-4 and DOMAINS[p.argmax()] == "Finance & comptabilité"
    assert np.allclose(p, domain_model("bilstm").predict([text])[0])


def test_french_offer_uses_multilingual_model():
    p = classify_domain("Nous recherchons un stagiaire pour gérer les réseaux sociaux de la marque et créer des contenus pour "
                        "nos campagnes de communication.")
    assert max(p, key=p.get) == "Marketing & communication"


def test_reports_match_saved_intent_model():
    report = json.loads((REPORTS / "intent.json").read_text(encoding="utf-8"))
    data = held_out()
    p = intent_model().predict([prepare(t) for t, _ in data])
    acc = np.mean([intent_model().labels[i] == y for i, (_, y) in zip(p.argmax(1), data)])
    # Tolérance de quatre phrases : E5 est en int8, et ONNX Runtime peut saturer sur les processeurs x64 sans VNNI
    # (77,2 % mesurés avec VNNI, 74,3 % sur un Core i5-8350U)
    assert abs(acc - report["models"][report["selected"]]["results"]["test"]["accuracy"]) <= 4.01 / len(data)
    assert not {t for t, _ in data} & {t for t, _, _ in train_examples()}


def test_selection_uses_validation():
    r = reports()
    assert r[selected()]["results"]["val"]["f1"] == max(r[k]["results"]["val"]["f1"] for k in r if k != "tfidf")


def test_catalog():
    df = engine.catalog()
    assert len(df) > 1000 and df.id.is_unique and set(df.domain) <= set(DOMAINS)
    assert len(engine.vectors()) == len(df)


def test_search():
    assert engine.search("stage en comptabilité").head(5).domain.eq("Finance & comptabilité").mean() >= 0.6
    assert engine.search(location="Boston").location.str.contains("Boston").all()
    assert engine.search(skills=["Python"]).skill_counts.map(lambda c: "Python" in c).all()
    assert engine.search(company="zzzz").empty


def test_recommendations(scores):
    best = engine.recommend(scores, 10)
    assert len(best) == 10 and best[0][1].ranking >= best[-1][1].ranking
    assert sum(o["domain"] in DEMO["domains"] for o, _ in best) >= 7
    assert scores == engine.score_all(DEMO)


@pytest.mark.parametrize("text,intent", [
    ("je cherche un stage en marketing", "chercher_stage"), ("quelles compétences me manquent ?", "competences_manquantes"),
    ("comment améliorer mon cv", "conseils_cv"), ("bonjour", "salutation"), ("pourquoi ce score", "expliquer_score")])
def test_intents(text, intent):
    assert classify(text)[0] == intent


def test_assistant_context(scores):
    bot = Assistant(DEMO, scores, [], {})
    first = bot.reply("je cherche un stage en marketing")
    second = bot.reply("quelles compétences me manquent pour la deuxième offre ?")
    assert second["offers"] == [first["offers"][1]]
    assert "Casablanca" in bot.reply("un stage à Casablanca en finance")["text"]


def test_assistant_answers_every_intent(scores):
    for profile, sc in ((DEMO, scores), ({**DEMO, "skills": {}, "specialty": "", "domains": []}, {})):
        for phrase, _ in held_out():
            assert Assistant(profile, sc, [], {}).reply(phrase)["text"]
    assert Assistant(DEMO, scores, [], {}).reply("xqzt")["text"]


def test_interview(scores):
    assert set(TECH) <= set(SKILLS)
    offer, m = engine.recommend(scores, 1)[0]
    questions = build_questions(offer, DEMO, m, 8)
    assert len(questions) == 8 and offer["title"] in questions[0]["question"]
    q = {"skill": "SQL", "question": TECH["SQL"][0], "expected": TECH["SQL"][1], "star": False}
    good = evaluate(q, "INNER JOIN renvoie les lignes présentes dans les deux tables. LEFT JOIN garde toutes les lignes de la "
                       "table de gauche et met NULL quand il n'y a pas de correspondance.")
    off = evaluate(q, "J'aime beaucoup le football et je joue tous les samedis avec mes amis dans un club de ma ville.")
    assert good["score"] >= 70 and off["score"] <= 30 and evaluate(q, "oui")["score"] == 0

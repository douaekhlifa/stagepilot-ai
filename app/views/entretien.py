import streamlit as st

from app import state
from app.ui.components import bullets, fr_date, header, need_profile, pick_offer, section, stats
from chatbot.interview import build_questions, evaluate
from recommendation.matching import pct


def _reset() -> None:
    st.session_state.pop("itw", None)


def _result(itw: dict) -> None:
    results = itw["results"]
    average = round(sum(r["score"] for r in results) / len(results))
    if not itw.get("saved"):
        state.db().add_interview(state.uid(), itw["offer_id"], itw["title"], average,
                                 [{"question": q["question"], "answer": a, "score": r["score"]}
                                  for q, a, r in zip(itw["questions"], itw["answers"], results)])
        itw["saved"] = True
    section(f"Bilan : {itw['title']}")
    best = max(range(len(results)), key=lambda i: results[i]["score"])
    worst = min(range(len(results)), key=lambda i: results[i]["score"])
    stats([(f"{average}/100", "note moyenne"), (f"{results[best]['score']}/100", f"meilleure réponse : question {best + 1}"),
           (f"{results[worst]['score']}/100", f"à retravailler : question {worst + 1}")])
    for i, (q, a, r) in enumerate(zip(itw["questions"], itw["answers"], results), 1):
        with st.expander(f"Question {i} · {q['type']} · {r['score']}/100"):
            st.markdown(f"**{q['question']}**")
            st.text(a or "Question passée")
            if r["advice"]:
                bullets(r["advice"], "warn")
    if st.button("Recommencer un entretien", type="primary"):
        _reset()
        st.rerun()


def _feedback(r: dict) -> None:
    with st.container(border=True, key="card-feedback"):
        st.metric("Évaluation de votre réponse", f"{r['score']}/100")
        for c in r["criteria"]:
            st.progress(c["value"] / 100, f"{c['label']} : {c['value']} % (compte pour {pct(c['weight'])})")
        if r["strengths"]:
            bullets(r["strengths"])
        if r["advice"]:
            bullets(r["advice"], "warn")


def render() -> None:
    header("Simulateur d'entretien", "Des questions adaptées à l'offre et à votre profil, avec un retour structuré après chaque réponse.")
    itw = st.session_state.get("itw")
    if not itw:
        if need_profile():
            return
        offer = pick_offer("entretien")
        if not offer:
            return
        count = st.segmented_control("Nombre de questions", [4, 6, 8], default=6, key="itw-count") or 6
        qs = build_questions(offer, state.profile(), state.match_for(offer["id"]), count)
        section("Au programme")
        bullets([q["type"] + (f" : {q['skill']}" if q["skill"] else "") for q in qs])
        st.caption("L'évaluation porte sur la structure et les points abordés. Elle ne remplace pas l'avis d'un professionnel.")
        if st.button("Commencer l'entretien", type="primary"):
            st.session_state.itw = {"offer_id": offer["id"], "title": offer["title"], "questions": qs, "answers": [],
                                    "results": [], "step": 0}
            st.rerun()
        past = state.db().interviews(state.uid())
        if past:
            section("Entretiens précédents")
            bullets([f"{p['title']} : {p['score']:.0f}/100, le {fr_date(p['created_at'])}" for p in past[:6]])
        return
    if itw["step"] >= len(itw["questions"]):
        _result(itw)
        return
    i, q = itw["step"], itw["questions"][itw["step"]]
    st.progress(i / len(itw["questions"]), f"Question {i + 1} sur {len(itw['questions'])} · {itw['title']}")
    section(q["question"], q["type"] + (f" · {q['skill']}" if q["skill"] else ""))
    answered = len(itw["results"]) > i
    if answered:
        st.text(itw["answers"][i])
        _feedback(itw["results"][i])
        if st.button("Question suivante" if i + 1 < len(itw["questions"]) else "Voir le bilan", type="primary", key=f"next-{i}"):
            itw["step"] += 1
            st.rerun()
        if st.button("Refaire cette réponse", key=f"redo-{i}"):
            itw["results"].pop()
            itw["answers"].pop()
            st.rerun()
        return
    with st.form(f"answer-{i}"):
        text = st.text_area("Votre réponse", height=190, max_chars=4000,
                            placeholder="Répondez comme à l'oral : contexte, action, résultat.")
        with st.container(horizontal=True):
            ok = st.form_submit_button("Évaluer ma réponse", type="primary")
            skip = st.form_submit_button("Passer la question")
    if ok and not text.strip():
        st.error("Écrivez une réponse avant de l'évaluer.")
    elif ok or skip:
        with st.spinner("Analyse de votre réponse…"):
            result = evaluate(q, text if ok else "")
        itw["answers"].append(text if ok else "")
        itw["results"].append(result)
        if skip:
            itw["step"] += 1
        st.rerun()
    if st.button("Quitter l'entretien", type="tertiary"):
        _reset()
        st.rerun()

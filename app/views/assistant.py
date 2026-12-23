import streamlit as st

from app import state
from app.ui.components import header, offer_card
from chatbot.assistant import INTENT_LABELS, Assistant

START = ["Recommande-moi un stage", "Quelles compétences sont demandées en data ?", "Comment améliorer mon CV ?",
         "Prépare-moi à un entretien"]
PAGE_LABELS = {"profil": "Ouvrir mon profil", "recherche": "Ouvrir la recherche", "ecarts": "Voir les écarts",
               "parcours": "Ouvrir mon parcours", "cv": "Analyser mon CV", "candidatures": "Voir mes candidatures",
               "entretien": "Lancer le simulateur", "analyse": "Voir l'analyse", "modeles": "Voir les modèles"}
from recommendation.matching import pct


def _send(text: str) -> None:
    db, uid = state.db(), state.uid()
    db.add_message(uid, "user", text)
    bot = Assistant(state.profile(), state.scores(), state.applications(), st.session_state.setdefault("chat", {}),
                    state.custom_offers(), st.session_state.get("cv"))
    if st.session_state.get("offer_id"):
        bot.state.setdefault("offer", st.session_state.offer_id)
    with st.spinner("Je consulte vos données…"):
        out = bot.reply(text)
    db.add_message(uid, "assistant", out["text"], {k: v for k, v in out.items() if k != "text"})


def render() -> None:
    header("Assistant", "Posez vos questions en français. Les réponses proviennent du catalogue, de votre profil et de vos candidatures.")
    prompt = st.chat_input("Écrivez votre question", max_chars=600)
    pending = st.session_state.pop("ask", None)
    if prompt or pending:
        _send((prompt or pending).strip())
    history = state.db().messages(state.uid())
    if not history:
        st.markdown("Quelques questions pour commencer :")
        with st.container(horizontal=True):
            for q in START:
                if st.button(q, key=f"start-{q}"):
                    st.session_state.ask = q
                    st.rerun()
        return
    last = history[-1]["id"]
    for msg in history[-30:]:
        with st.chat_message(msg["role"], avatar=":material/person:" if msg["role"] == "user" else ":material/flight_takeoff:"):
            st.markdown(msg["content"])
            meta = msg["meta"]
            if msg["role"] == "user":
                continue
            offers = [o for o in map(state.offer, meta.get("offers", [])) if o]
            if len(offers) > 1:
                for i, o in enumerate(offers):
                    offer_card(o, state.match_for(o["id"]), f"m{msg['id']}-{i}", description=False)
            with st.container(horizontal=True):
                page = meta.get("page")
                if page and st.button(PAGE_LABELS[page], key=f"page-{msg['id']}", type="primary"):
                    if offers:
                        st.session_state.offer_id = offers[0]["id"]
                    state.go(page)
                if msg["id"] == last:
                    for q in meta.get("suggestions", []):
                        if st.button(q, key=f"sug-{msg['id']}-{q}"):
                            st.session_state.ask = q
                            st.rerun()
            label = INTENT_LABELS.get(meta.get("intent"), "Demande de précision")
            st.caption(f"Intention détectée par le modèle : {label} ({pct(meta.get('confidence', 0))})")
    if st.button("Effacer la conversation", key="clear", type="tertiary", icon=":material/delete:"):
        state.db().clear_messages(state.uid())
        st.session_state.pop("chat", None)
        st.rerun()

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from app import state
from app.ui import theme
from app.ui.components import bullets, fr_date, header, need_profile, offer_card, section, stats
from database.db import STATUSES
from preprocessing.skills import SKILLS
from recommendation.matching import pct
from recommendation import engine


def _distribution(values: list[int]) -> go.Figure:
    counts, edges = np.histogram(values, bins=range(0, 101, 10))
    labels = [f"{a}–{a + 10}" for a in edges[:-1]]
    colors = [theme.VIOLET if a >= 60 else "#C9C2EE" for a in edges[:-1]]
    fig = go.Figure(go.Bar(x=labels, y=counts, marker=dict(color=colors, cornerradius=4), text=counts,
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{y} offres entre %{x} %<extra></extra>"))
    fig.update_yaxes(visible=False)
    fig.update_xaxes(showgrid=False, tickangle=0, tickfont=dict(size=11))
    return theme.style(fig, 250)


def _demand(profile: dict) -> go.Figure:
    domain = profile["domains"][0] if profile["domains"] else None
    df = engine.market_skills(domain, 9).iloc[::-1]
    owned = [s in profile["skills"] for s in df.skill]
    fig = go.Figure()
    for flag, color, name in ((True, theme.VIOLET, "Dans votre profil"), (False, "#C9C2EE", "Absente de votre profil")):
        rows = df[[o == flag for o in owned]]
        fig.add_bar(y=rows.skill, x=rows.share, orientation="h", name=name, marker=dict(color=color, cornerradius=4),
                    text=[f"{pct(v)}" for v in rows.share], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y} : %{pct(x)} des offres<extra></extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=df.skill.tolist(), showgrid=False)
    fig.update_xaxes(visible=False, range=[0, df.share.max() * 1.18])
    return theme.style(fig, 330, legend=True)


def render() -> None:
    p = state.profile()
    first = p["name"].split(" ")[0] if p["name"] else ""
    header(f"Bonjour {first}".strip(), "Voici où en est votre recherche de stage et ce qui mérite votre attention.")
    done, missing = state.completion(p)
    if need_profile():
        section("Offres récentes du catalogue")
        for o in engine.search().head(3).id:
            offer_card(state.offer(o), None, f"recent-{o}")
        return

    scores, apps = state.scores(), state.applications()
    values = [m.score for m in scores.values()]
    best = engine.recommend(scores, 4, exclude=state.applied_ids())
    active = sum(a["status"] in ("Envoyée", "En attente") for a in apps)
    stats([(f"{sum(v >= 60 for v in values)}", "offres compatibles à 60 % ou plus"),
           (f"{max(values)} %", "meilleure compatibilité du catalogue"),
           (str(active), "candidatures en cours de traitement"), (f"{done} %", "de votre profil est complété")])
    if missing:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"Pour affiner vos scores, ajoutez {', '.join(missing[:3])}.")
            if st.button("Compléter mon profil", key="complete"):
                state.go("profil")

    section("Recommandées pour vous", "Classement combinant compatibilité, proximité sémantique et domaine visé.")
    for offer, m in best[:3]:
        offer_card(offer, m, f"reco-{offer['id']}")
    if st.button("Voir toutes les offres", key="all"):
        state.go("recherche")

    a, b = st.columns(2, gap="large")
    with a:
        section("Répartition de vos scores", f"Nombre d'offres par tranche de compatibilité, en %.")
        theme.chart(_distribution(values), "distribution")
    with b:
        target = p["domains"][0] if p["domains"] else "tous domaines"
        section("Compétences les plus demandées", f"Part des offres « {target} » qui citent chaque compétence.")
        theme.chart(_demand(p), "demand")

    a, b = st.columns(2, gap="large")
    with a:
        section("Vos compétences", "Niveaux déclarés dans votre profil.")
        hard = sorted(((s, l) for s, l in p["skills"].items() if not SKILLS[s].is_soft), key=lambda x: (-x[1], x[0]))[:8]
        fig = go.Figure(go.Bar(y=[s for s, _ in hard][::-1], x=[l for _, l in hard][::-1], orientation="h",
                               marker=dict(color=theme.VIOLET, cornerradius=4), hovertemplate="%{y}<extra></extra>"))
        fig.update_xaxes(range=[0, 3.35], tickvals=[1, 2, 3], ticktext=["Débutant", "Intermédiaire", "Avancé"])
        fig.update_yaxes(showgrid=False)
        theme.chart(theme.style(fig, 300), "skills")
    with b:
        section("Activité de candidature")
        events = state.db().application_events(state.uid())[:5]
        if events:
            st.markdown(" · ".join(f"**{sum(x['status'] == s for x in apps)}** {s.lower()}" for s in STATUSES
                                   if any(x["status"] == s for x in apps)))
            bullets([f"{e['title']} ({e['company']}) : {e['status'].lower()}, le {fr_date(e['at'])}" for e in events])
        else:
            st.markdown("Aucune candidature pour l'instant. Ajoutez une offre au suivi pour en garder la trace.")
        if st.button("Gérer mes candidatures", key="apps"):
            state.go("candidatures")

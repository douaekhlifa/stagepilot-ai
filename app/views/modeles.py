import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.ui import theme
from app.ui.components import header, section, stats
from chatbot.assistant import INTENT_LABELS
from models.inference import REPORTS
from models.selection import NAMES, reports, selected
from recommendation.engine import DATA
from recommendation.matching import pct

SCALE = [[0, "#F8F8FC"], [0.15, "#DCD5FC"], [0.5, "#A08CF8"], [1, "#4A2FC4"]]
INTENT_MODELS = {"bilstm": "BiLSTM + attention", "transformer": "Transformer entraîné de zéro",
                 "e5_head": "E5 multilingue + tête neuronale"}


def _table(models: dict, names: dict, split: str) -> pd.DataFrame:
    return pd.DataFrame([{"Modèle": names[k], "Accuracy": m["results"][split]["accuracy"],
                          "Précision": m["results"][split]["precision"], "Rappel": m["results"][split]["recall"],
                          "F1 macro": m["results"][split]["f1"]} for k, m in models.items()])


def _show(df: pd.DataFrame) -> None:
    st.dataframe(df.style.format({c: lambda v: pct(v, 1) for c in df.columns[1:]}), hide_index=True, width="stretch")


def _confusion(result: dict, labels: list[str]) -> go.Figure:
    raw = result["confusion"]
    share = [[v / max(1, sum(r)) for v in r] for r in raw]
    fig = go.Figure(go.Heatmap(z=share, x=labels, y=labels, customdata=raw, colorscale=SCALE, zmin=0, zmax=1, xgap=2, ygap=2,
                               text=[[str(v) if v else "" for v in r] for r in raw], texttemplate="%{text}", showscale=False,
                               hovertemplate="Réel : %{y}<br>Prédit : %{x}<br>%{customdata} cas (%{z:.0%})<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(tickangle=-40, showgrid=False)
    return theme.style(fig, 560)


def _history(models: dict, names: dict) -> go.Figure:
    fig = go.Figure()
    for (k, m), color in zip(models.items(), (theme.VIOLET, theme.TEAL, "#D9822B")):
        fig.add_scatter(x=[h["epoch"] for h in m["history"]], y=[h["val_f1"] for h in m["history"]], name=names[k],
                        mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                        hovertemplate="Époque %{x} : %{y:.1%}<extra>" + names[k] + "</extra>")
    fig.update_yaxes(tickformat=".0%")
    fig.update_xaxes(title="Époque")
    return theme.style(fig, 300, legend=True)


def render() -> None:
    header("Modèles et données", "Tous les chiffres de cette page sont lus dans les rapports produits par les scripts d'entraînement.")
    data = json.loads((DATA / "stats.json").read_text(encoding="utf-8"))
    rep, best = reports(), selected()
    fmt = lambda n: f"{n:,}".replace(",", "\u202f")
    stats([(fmt(data["raw_rows"]), "annonces dans le dataset d'origine"), (fmt(data["corpus"]), "annonces étiquetées pour l'entraînement"),
           (fmt(data["internships"]), "vrais stages dans le catalogue"),
           (pct(rep[best]["results"]["test"]["f1"], 1), "F1 macro du modèle profond retenu, sur le test")])
    tabs = st.tabs(["Domaine des offres", "Intentions du chatbot", "Données", "Limites"])
    with tabs[0]:
        section("Comparaison des modèles", "Le modèle lit la description seule, sans l'intitulé, et prédit l'un des 12 domaines.")
        split = st.segmented_control("Jeu d'évaluation", ["test", "internships", "val"], default="test", key="split",
                                     format_func={"test": "Test", "internships": "Stages (jamais vus)", "val": "Validation"}.get) or "test"
        _show(_table(rep, NAMES, split))
        if split == "internships":
            st.caption("Les stages sont totalement exclus de l'entraînement. Ce test mesure la généralisation à des annonces d'un autre type.")
        st.markdown(f"Modèle profond retenu sur la validation : **{NAMES[best]}**.")
        if rep["tfidf"]["results"]["test"]["f1"] > rep[best]["results"]["test"]["f1"]:
            st.markdown("La référence TF-IDF reste devant, car elle lit toute l'annonce alors que les réseaux s'arrêtent à 200 mots. "
                        "Limitée à 200 mots, elle obtient 81,7 % de F1 macro sur le test et passe derrière le BiLSTM.")
        section("Apprentissage", "F1 macro de validation à chaque époque.")
        neural = {k: v for k, v in rep.items() if v["history"]}
        theme.chart(_history(neural, NAMES), "history-domain")
        section("Matrice de confusion", "Lignes : domaine réel. Colonnes : domaine prédit.")
        kind = st.selectbox("Modèle", list(rep), list(rep).index(best), format_func=NAMES.get)
        res = rep[kind]["results"][split]
        theme.chart(_confusion(res, rep[kind]["labels"]), "confusion-domain")
        with st.expander("Résultats par classe"):
            _show(pd.DataFrame([{"Domaine": l, "Précision": v["precision"], "Rappel": v["recall"], "F1": v["f1"]}
                                for l, v in res["per_class"].items()]))
    with tabs[1]:
        intent = json.loads((REPORTS / "intent.json").read_text(encoding="utf-8"))
        section("Compréhension des messages", f"{len(intent['labels'])} intentions. Le test contient {intent['sizes']['test']} phrases "
                                              "écrites séparément, sans gabarit commun avec l'entraînement.")
        _show(_table(intent["models"], INTENT_MODELS, "test"))
        st.markdown(f"Modèle utilisé par l'assistant : **{INTENT_MODELS[intent['selected']]}**, choisi sur la validation. "
                    "Le petit corpus français favorise nettement le modèle pré-entraîné.")
        theme.chart(_history(intent["models"], INTENT_MODELS), "history-intent")
        theme.chart(_confusion(intent["models"][intent["selected"]]["results"]["test"],
                               [INTENT_LABELS[l] for l in intent["labels"]]), "confusion-intent")
    with tabs[2]:
        section("Du dataset au catalogue")
        st.markdown(f"Source : [datastax/linkedin_job_listings](https://huggingface.co/datasets/datastax/linkedin_job_listings) "
                    "sur Hugging Face, des annonces LinkedIn publiées en mars et avril 2024.")
        steps = [("Annonces d'origine", "raw_rows"), ("Description d'au moins 200 caractères", "after_length_filter"),
                 ("Après suppression des doublons", "after_deduplication"), ("Étiquetées par les règles", "weakly_labeled"),
                 ("Corpus équilibré", "corpus"), ("Stages du catalogue", "internships")]
        fig = go.Figure(go.Bar(y=[s for s, _ in steps][::-1], x=[data[k] for _, k in steps][::-1], orientation="h",
                               marker=dict(color=theme.VIOLET, cornerradius=4), text=[fmt(data[k]) for _, k in steps][::-1],
                               textposition="outside", cliponaxis=False, hovertemplate="%{y} : %{text}<extra></extra>"))
        fig.update_xaxes(visible=False, range=[0, data["raw_rows"] * 1.12])
        fig.update_yaxes(showgrid=False)
        theme.chart(theme.style(fig, 290), "funnel")
        st.dataframe(pd.DataFrame([{"Domaine": k, "Entraînement": v.get("train", 0), "Validation": v.get("val", 0),
                                    "Test": v.get("test", 0)} for k, v in data["classes"].items()]),
                     hide_index=True, width="stretch")
    with tabs[3]:
        st.markdown(f"""
- **Étiquettes faibles.** Le domaine d'entraînement vient de règles appliquées à l'intitulé, pas d'une annotation humaine. Les scores mesurent donc l'accord avec ces règles.
- **Données américaines et archivées.** Les annonces datent de 2024 et sont surtout situées aux États-Unis. Elles servent à démontrer la méthode, pas à postuler directement.
- **Durée souvent absente.** Seuls {data['internships_with_duration']} stages sur {data['internships']} précisent une durée. L'application l'indique au lieu d'inventer une valeur.
- **Compétences par dictionnaire.** Une compétence absente du référentiel de 126 entrées n'est pas détectée.
- **Poids choisis à la main.** Les pondérations du score sont documentées, mais elles n'ont pas été apprises sur des recrutements réels.
- **Intentions en français uniquement.** Le corpus du chatbot est petit et rédigé pour ce projet.
""")

"""Composants d'interface partagés par toutes les pages."""
from __future__ import annotations

import re
from datetime import date
from html import escape

import streamlit as st

from app import state
from preprocessing.skills import SKILLS
from recommendation.matching import LABELS, LEVEL_CREDIT, Match, pct

MONTHS = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
LOGO = '<span class="sp-logo" role="img" aria-label="StagePilot"></span>'


def icon(kind: str) -> str:
    """Icônes dessinées en CSS (`theme.py`) : st.html retire les balises SVG."""
    return f'<span class="sp-ic {kind}" aria-hidden="true"></span>'


STATUS = {"acquired": "Acquise", "improve": "À renforcer", "missing": "Manquante"}


def typo(text: str) -> str:
    """Texte échappé avec les espaces insécables de la typographie française."""
    text = re.sub(r"« ", "«\u00a0", text)
    return escape(re.sub(r" ([»:;?!%])", "\u00a0\\1", text))


def header(title: str, text: str) -> None:
    st.html(f'<div class="sp-head"><h1>{typo(title)}</h1><p>{typo(text)}</p></div>')


def section(title: str, text: str = "") -> None:
    st.html(f'<div class="sp-h2" role="heading" aria-level="2">{typo(title)}</div>'
            + (f'<p class="sp-sub">{typo(text)}</p>' if text else ""))


def stats(items: list[tuple[str, str]]) -> None:
    st.html('<div class="sp-stats">' + "".join(
        f'<div class="sp-stat"><b>{typo(str(v))}</b><span>{typo(l)}</span></div>' for v, l in items) + "</div>")


def fr_date(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def excerpt(text: str, size: int = 210) -> str:
    text = re.sub(r"\s+", " ", text)
    return text if len(text) <= size else text[:size].rsplit(" ", 1)[0] + "…"


def meta(offer: dict) -> str:
    items = [offer["location"] or "Lieu non précisé", "À distance" if offer["remote"] else "", offer["schedule"],
             f"Durée : {offer['duration']}" if offer.get("duration") else "Durée non précisée",
             ("Ajoutée le " if offer.get("custom") else "Publiée le ") + fr_date(offer["published"])]
    return '<div class="sp-meta">' + "".join(f"<span>{escape(i)}</span>" for i in items if i) + "</div>"


def chips(offer: dict, m: Match | None, limit: int = 8) -> str:
    counts = offer["skill_counts"]
    names = sorted(counts, key=lambda s: (SKILLS[s].is_soft, -counts[s], s))
    status = {s.name: s.status for s in m.skills} if m else {}
    css = {"acquired": "ok", "improve": "near"}
    out = "".join(f'<span class="sp-chip {css.get(status.get(n), "")}">{escape(n)}</span>' for n in names[:limit])
    more = f'<span class="sp-chip">+{len(names) - limit}</span>' if len(names) > limit else ""
    return f'<div class="sp-chips">{out}{more}</div>' if out else '<span class="sp-note">Aucune compétence repérée</span>'


def mini_runway(m: Match) -> str:
    """Version réduite de la piste : largeur = poids du critère, remplissage = résultat."""
    label = ", ".join(f"{LABELS[k]} {pct(m.parts[k])}" for k in m.weights)
    return f'<div class="sp-mini" role="img" aria-label="{escape(label)}" title="{escape(label)}">' + "".join(
        f'<i style="flex:{w:.4f} 1 0"><u style="width:{100 * m.parts[k]:.0f}%"></u></i>'
        for k, w in m.weights.items()) + "</div>"


def runway(offer: dict, m: Match) -> None:
    """Signature visuelle : la « piste ». La surface remplie est exactement égale au score."""
    top = max(m.weights.values())
    segs = "".join(
        f'<div class="sp-seg" style="flex:{w:.4f} 1 0;--w:{100 * w / top:.1f}%"><div class="bar"><u style="width:{100 * m.parts[k]:.1f}%"></u></div>'
        f'<div class="lab">{LABELS[k]}</div><div class="val">{100 * w * m.parts[k]:.0f} / {100 * w:.0f} pts</div></div>'
        for k, w in m.weights.items())
    st.html(f'<div class="sp-hero"><div class="top"><div><h2>{escape(offer["title"])}</h2><div class="co">'
            f'{escape(offer["company"])} · {escape(offer["location"] or "Lieu non précisé")}</div></div>'
            f'<div><div class="num">{m.score}<small>%</small></div><div class="cap">de compatibilité, fiabilité '
            f'{escape(m.confidence)}</div></div></div><div class="sp-run" role="img" aria-label="Détail du score">{segs}</div></div>')


def bullets(items: list[str], kind: str = "ok") -> None:
    mark = icon("acquired" if kind == "ok" else "warn")
    st.html('<ul class="sp-list">' + "".join(f"<li>{mark}{typo(i)}</li>" for i in items) + "</ul>")


def gap_table(m: Match, student: dict[str, int], soft: bool = False) -> None:
    """Niveau actuel (barre) face au niveau attendu en stage (repère vertical, « Intermédiaire »)."""
    rows = []
    for s in m.skills:
        if SKILLS[s.name].is_soft != soft:
            continue
        label = STATUS[s.status]
        note = (f"Proche de {s.via}, que vous connaissez" if s.via and s.name not in student else
                "Niveau débutant à consolider" if s.status == "improve" else
                "Absente de votre profil" if s.status == "missing" else "Niveau suffisant")
        weight = "Essentielle" if s.weight >= 1.5 else "Demandée"
        rows.append(f'<tr><td><b>{escape(s.name)}</b><div class="sp-note">{weight}</div></td>'
                    f'<td style="width:34%"><div class="track" role="img" aria-label="Niveau {pct(s.credit)}">'
                    f'<u style="width:{100 * s.credit:.0f}%"></u><s style="left:{100 * LEVEL_CREDIT[2]:.0f}%"></s></div></td>'
                    f'<td><span class="sp-st {s.status}">{icon(s.status)}{label}</span></td>'
                    f'<td class="opt sp-note">{escape(note)}</td></tr>')
    if rows:
        st.html('<table class="sp-gap"><thead><tr><th>Compétence</th><th>Votre niveau et le repère attendu</th><th>État</th>'
                f'<th class="opt">Explication</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')
    else:
        st.info("L'annonce ne cite aucune compétence de ce type.")


def offer_card(offer: dict, m: Match | None, key: str, description: bool = True) -> None:
    side = (f'<div class="sp-side"><div class="sp-big">{m.score}<small>%</small></div>'
            f'<div class="sp-cap">de compatibilité{", fiabilité faible" if m.confidence == "faible" else ""}</div>{mini_runway(m)}</div>' if m else
            '<div class="sp-side sp-note">Complétez votre profil pour obtenir un score.</div>')
    with st.container(border=True, key=f"card-{key}"):
        st.html(f'<div class="sp-offer"><div><h3>{escape(offer["title"])}</h3><div class="sp-co">{escape(offer["company"])}'
                f' <span class="sp-note">· {escape(offer["domain"])}</span></div>{meta(offer)}'
                + (f'<p class="sp-desc">{escape(excerpt(offer["description"]))}</p>' if description else "")
                + f'{chips(offer, m)}</div>{side}</div>')
        with st.container(horizontal=True):
            if st.button("Voir l'analyse", key=f"{key}-open", type="primary"):
                state.open_offer(offer["id"])
            saved = offer["id"] in state.applied_ids()
            if st.button("Déjà suivie" if saved else "Ajouter au suivi", key=f"{key}-save", disabled=saved):
                state.track(offer)
            if st.button("Lire l'annonce", key=f"{key}-read"):
                read_offer(offer)


@st.dialog("Annonce", width="large")
def read_offer(offer: dict) -> None:
    st.html(f'<div class="sp-offer" style="grid-template-columns:1fr"><div><h3>{escape(offer["title"])}</h3>'
            f'<div class="sp-co">{escape(offer["company"])}</div>{meta(offer)}</div></div>')
    if not offer.get("custom"):
        st.caption("Texte original du dataset. L'annonce date de 2024 et peut ne plus être ouverte.")
    st.text(offer["description"])
    if str(offer.get("url", "")).startswith("https://"):
        st.link_button("Page d'origine sur LinkedIn", offer["url"])


def pick_offer(key: str) -> dict | None:
    """Sélecteur commun aux pages d'analyse : offre ouverte, offres ajoutées, candidatures et recommandations."""
    ids = state.shortlist()
    if not ids:
        st.info("Complétez votre profil ou ouvrez une offre depuis la recherche pour lancer l'analyse.")
        if st.button("Rechercher un stage", type="primary", key=f"{key}-search"):
            state.go("recherche")
        return None
    current = st.session_state.get("offer_id")
    labels: dict[str, str] = {}
    for oid in ids:
        o, m = state.offer(oid), state.match_for(oid)
        label = f"{o['title']} · {o['company']}" + (f" ({m.score} %)" if m else "")
        labels[label if label not in labels else f"{label} · {o['location']} · {oid[-4:]}"] = oid
    index = ids.index(current) if current in ids else 0
    chosen = labels[st.selectbox("Stage analysé", list(labels), index=index, key=f"{key}-{current}")]
    if chosen != current:
        st.session_state.offer_id = chosen
        st.rerun()
    return state.offer(chosen)


def need_profile() -> bool:
    if state.ready():
        return False
    st.info("Indiquez votre spécialité et au moins une compétence pour obtenir des analyses personnalisées.")
    with st.container(horizontal=True):
        if st.button("Compléter mon profil", type="primary", key="need-profile"):
            state.go("profil")
        if st.button("Importer mon CV", key="need-cv"):
            state.go("cv")
    return True

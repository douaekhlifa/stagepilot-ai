"""Catalogue de stages, recherche hybride et recommandations."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from preprocessing.skills import count_skills, extract_skills
from preprocessing.text import clean_text, normalize, tokenize
from recommendation.domains import DOMAINS
from recommendation.embeddings import encode
from recommendation.matching import Match, match, profile_text

DATA = Path(__file__).resolve().parent.parent / "data" / "processed"
STOP = set("un une des le la les de du d en a au aux et ou pour dans sur avec je cherche stage stages offre offres "
           "intern internship the of in and for to an mon ma mes chez par qui que".split())


@lru_cache(maxsize=1)
def catalog() -> pd.DataFrame:
    df = pd.read_parquet(DATA / "catalog.parquet")
    df["skill_counts"] = df.skill_counts.map(json.loads)
    df["domain_probs"] = [dict(zip(DOMAINS, map(float, p))) for p in df.domain_probs]
    df["duration"] = df.duration.astype(object).where(df.duration.notna(), None)
    df["min_years"] = [None if pd.isna(v) else int(v) for v in df.min_years]
    df["min_years"] = df.min_years.astype(object).where(df.min_years.notna(), None)
    df["key"] = (df.title + " " + df.company).map(lambda t: set(tokenize(t)))
    df["place"] = df.location.map(normalize)
    return df


@lru_cache(maxsize=1)
def vectors() -> np.ndarray:
    return np.load(DATA / "embeddings.npy").astype(np.float32)


@lru_cache(maxsize=1)
def by_id() -> dict[str, dict]:
    return {o["id"]: o for o in catalog().drop(columns=["key", "place"]).to_dict("records")}


@lru_cache(maxsize=512)
def _cosine(query: str) -> np.ndarray:
    return vectors() @ encode([query])[0]


def _bounds(cos: np.ndarray) -> tuple[float, float]:
    return float(np.median(cos)), float(np.sort(cos)[-5:].mean())


def semantic_scores(query: str) -> np.ndarray:
    """Cosinus ramené entre 0 (médiane du catalogue) et 1 (moyenne des cinq offres les plus proches).

    Les cosinus bruts du modèle E5 sont tous compris entre 0,7 et 0,9 : ils ne se lisent pas directement.
    """
    cos = _cosine(query)
    lo, hi = _bounds(cos)
    return np.clip((cos - lo) / max(hi - lo, 1e-6), 0, 1)


def lexical_scores(query: str) -> np.ndarray:
    """Part des mots et compétences de la requête présents dans l'intitulé, l'entreprise ou les compétences."""
    df = catalog()
    words = {t for t in tokenize(query) if t not in STOP and t != "<num>"}
    skills = extract_skills(query)
    total = len(words) + 2 * len(skills)
    if not total:
        return np.zeros(len(df))
    return np.array([(len(words & k) + 2 * sum(s in c for s in skills)) / total
                     for k, c in zip(df.key, df.skill_counts)])


def search(query: str = "", domains=(), location: str = "", skills=(), schedules=(), remote: bool = False,
           company: str = "", with_duration: bool = False) -> pd.DataFrame:
    """Filtres stricts puis score = 0,65 sémantique + 0,35 lexical."""
    df = catalog()
    keep = pd.Series(True, df.index)
    if domains:
        keep &= df.domain.isin(list(domains))
    if location.strip():
        keep &= df.place.str.contains(normalize(location.strip()), regex=False)
    if company.strip():
        keep &= df.company.map(normalize).str.contains(normalize(company.strip()), regex=False)
    if skills:
        keep &= df.skill_counts.map(lambda c: all(s in c for s in skills))
    if schedules:
        keep &= df.schedule.isin(list(schedules))
    if remote:
        keep &= df.remote
    if with_duration:
        keep &= df.duration.notna()
    out = df.assign(relevance=0.0)
    if query.strip():
        out["relevance"] = 0.65 * semantic_scores(query.strip()) + 0.35 * lexical_scores(query)
        keep &= out.relevance >= 0.18
    return out[keep].sort_values(["relevance", "published", "id"], ascending=[False, False, True])


def has_profile(profile: dict) -> bool:
    return bool(profile.get("skills")) and bool(profile.get("specialty") or profile.get("domains"))


def score_all(profile: dict) -> dict[str, Match]:
    sem = semantic_scores(profile_text(profile))
    return {o["id"]: match(profile, o, float(s)) for o, s in zip(by_id().values(), sem)}


def recommend(scores: dict[str, Match], limit: int = 10, exclude=()) -> list[tuple[dict, Match]]:
    """Classement final, en limitant à deux offres par entreprise et sans répéter un même intitulé."""
    out, seen, per_company = [], set(), {}
    for oid, m in sorted(scores.items(), key=lambda kv: (-kv[1].ranking, kv[0])):
        offer = by_id()[oid]
        key = (normalize(offer["title"]), offer["company"])
        if oid in exclude or key in seen or per_company.get(offer["company"], 0) >= 2:
            continue
        seen.add(key)
        per_company[offer["company"]] = per_company.get(offer["company"], 0) + 1
        out.append((offer, m))
        if len(out) == limit:
            break
    return out


def similarity_to(profile: dict, text: str) -> float:
    """Similarité d'une offre hors catalogue, sur la même échelle que le catalogue."""
    query = profile_text(profile)
    lo, hi = _bounds(_cosine(query))
    cos = float(encode([text], "passage")[0] @ encode([query])[0])
    return float(np.clip((cos - lo) / max(hi - lo, 1e-6), 0, 1))


def build_offer(title: str, company: str, location: str, description: str, remote: bool = False,
                schedule: str = "Stage") -> dict:
    """Analyse une annonce collée par l'étudiant avec les mêmes modèles que le catalogue."""
    from datetime import date

    from data.build_dataset import duration, min_years
    from models.selection import classify_domain

    text = clean_text(description)
    if len(text) < 120:
        raise ValueError("La description est trop courte : collez au moins 120 caractères de l'annonce.")
    if not title.strip():
        raise ValueError("Indiquez l'intitulé du stage.")
    probs = classify_domain(f"{title}. {text}")
    label, months = duration(description)
    return {"title": title.strip(), "company": company.strip() or "Entreprise non communiquée",
            "location": location.strip(), "description": re.sub(r"\n{3,}", "\n\n", description.strip()),
            "schedule": schedule, "remote": remote, "published": date.today().isoformat(), "duration": label,
            "duration_months": months, "min_years": min_years(description),
            "skill_counts": count_skills(f"{title}\n{description}"), "url": "",
            "domain": max(probs, key=probs.get), "domain_probs": probs, "custom": True}


def market_skills(domain: str | None = None, top: int = 10) -> pd.DataFrame:
    """Fréquence réelle des compétences techniques dans les offres du catalogue."""
    from preprocessing.skills import SKILLS

    df = catalog()
    if domain:
        df = df[df.domain == domain]
    counts: dict[str, int] = {}
    for c in df.skill_counts:
        for s in c:
            if not SKILLS[s].is_soft:
                counts[s] = counts.get(s, 0) + 1
    rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    return pd.DataFrame([{"skill": s, "offers": n, "share": n / max(1, len(df))} for s, n in rows])

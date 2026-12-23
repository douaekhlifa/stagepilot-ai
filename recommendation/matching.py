"""Compatibilité profil -> offre et classement final. Calcul déterministe, documenté dans docs/METHODOLOGIE.md.

Quatre signaux restent séparés :
  1. le domaine de l'offre (probabilités du modèle de Deep Learning) ;
  2. la similarité sémantique (cosinus entre embeddings) ;
  3. la compatibilité (cinq critères pondérés ci-dessous) ;
  4. le classement final, qui combine les trois.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from preprocessing.skills import SKILLS, count_skills
from preprocessing.text import normalize
from recommendation.domains import DOMAINS, SPECIALTIES, YEARS

WEIGHTS = {"skills": 0.45, "education": 0.20, "experience": 0.15, "preferences": 0.10, "location": 0.10}
LABELS = {"skills": "Compétences", "education": "Formation", "experience": "Expérience",
          "preferences": "Préférences", "location": "Localisation"}
RANKING = {"compatibility": 0.70, "semantic": 0.20, "domain": 0.10}

LEVEL_CREDIT = {1: 0.5, 2: 0.85, 3: 1.0}
LEVEL_NAMES = {1: "Débutant", 2: "Intermédiaire", 3: "Avancé"}
RELATED_CREDIT = 0.3   # compétence voisine : React quand l'offre demande Angular
NEUTRAL, PRIOR = 0.5, 1.0  # lissage : équivaut à une compétence fictive couverte à 50 %, utile si l'annonce en cite peu
TRUST = {"élevée": 1.0, "moyenne": 0.95, "faible": 0.80}  # le classement favorise les scores bien étayés
SOFT_WEIGHT = 0.35     # un savoir-être pèse moins qu'une compétence technique


def pct(value: float, digits: int = 0) -> str:
    """Pourcentage au format français : 0,567 donne « 57 % »."""
    return f"{100 * value:.{digits}f}".replace(".", ",") + "\u00a0%"


@dataclass
class SkillMatch:
    name: str
    weight: float
    credit: float
    status: str            # acquired | improve | missing
    via: str | None = None


@dataclass
class Match:
    score: int
    parts: dict[str, float | None]
    weights: dict[str, float]
    skills: list[SkillMatch]
    reasons: list[str]
    warnings: list[str]
    confidence: str
    semantic: float = 0.0
    domain_fit: float = 0.0
    ranking: float = 0.0
    details: dict = field(default_factory=dict)

    def names(self, status: str) -> list[str]:
        return [s.name for s in self.skills if s.status == status]


def skill_weights(offer: dict) -> dict[str, float]:
    """Importance d'une compétence : 1, ou 1,5 si elle est dans le titre ou citée au moins deux fois."""
    counts = offer.get("skill_counts") or {}
    in_title = count_skills(offer.get("title", ""))
    return {s: (SOFT_WEIGHT if SKILLS[s].is_soft else 1.5 if s in in_title or n >= 2 else 1.0)
            for s, n in counts.items() if s in SKILLS}


def match_skills(student: dict[str, int], offer: dict) -> list[SkillMatch]:
    out = []
    for name, weight in skill_weights(offer).items():
        if name in student:
            level = int(student[name])
            out.append(SkillMatch(name, weight, LEVEL_CREDIT[level], "improve" if level == 1 else "acquired",
                                  name if level == 1 else None))
            continue
        near = [r for r in SKILLS[name].related if r in student]
        out.append(SkillMatch(name, weight, RELATED_CREDIT, "improve", near[0]) if near
                   else SkillMatch(name, weight, 0.0, "missing"))
    return sorted(out, key=lambda s: (-s.weight, -s.credit, s.name))


def _education(profile: dict, offer: dict) -> tuple[float | None, str | None, str | None]:
    affinity = SPECIALTIES.get(profile.get("specialty") or "")
    if not affinity:
        return None, None, None
    probs = offer["domain_probs"]
    # Affinité moyenne de la spécialité, pondérée par la probabilité de chaque domaine
    fit = sum(affinity.get(d, 0.0) * probs.get(d, 0.0) for d in DOMAINS)
    needed, has = offer.get("min_years"), YEARS.get(profile.get("level", ""), 2)
    warning = None
    if needed is not None and has < needed:
        fit *= max(0.4, 1 - 0.2 * (needed - has))
        warning = f"L'offre mentionne un niveau Bac+{needed}, votre profil indique {profile['level']}."
    reason = f"Votre spécialité est cohérente avec le domaine « {offer['domain']} »." if fit >= 0.6 else None
    return fit, reason, warning


def _experience(profile: dict, wanted: dict[str, float]) -> tuple[float | None, str | None]:
    items = list(profile.get("experiences", [])) + list(profile.get("projects", []))
    hard = {s: w for s, w in wanted.items() if not SKILLS[s].is_soft}
    if not hard:
        return None, None
    if not items:
        return 0.0, None
    used: set[str] = set()
    relevant = 0
    for item in items:
        hit = set(count_skills(item)) & set(hard)
        relevant += bool(hit)
        used |= hit
    coverage = sum(hard[s] for s in used) / sum(hard.values())
    score = 0.6 * min(1.0, coverage * 1.5) + 0.4 * min(1.0, relevant / 2)
    reason = None
    if relevant:
        what = ", ".join(sorted(used, key=lambda s: -hard[s])[:3])
        reason = f"{relevant} de vos expériences ou projets utilise{'nt' if relevant > 1 else ''} déjà : {what}."
    return score, reason


def _preferences(profile: dict, offer: dict) -> float | None:
    parts = []
    if profile.get("domains"):
        parts.append(max(offer["domain_probs"].get(d, 0.0) for d in profile["domains"])
                     if offer["domain"] not in profile["domains"] else 1.0)
    if profile.get("internship_types") and offer.get("schedule"):
        parts.append(1.0 if offer["schedule"] in profile["internship_types"] else 0.0)
    return float(np.mean(parts)) if parts else None


def _location(profile: dict, offer: dict) -> tuple[float | None, str | None, str | None]:
    if offer.get("remote"):
        if profile.get("remote_ok"):
            return 1.0, "Le stage est proposé à distance, ce que vous acceptez.", None
        return 0.3, None, "Le stage est à distance alors que vous préférez être sur place."
    place = normalize(offer.get("location", ""))
    if not place:
        return None, None, None
    wanted = [l for l in [*profile.get("locations", []), profile.get("city", "")] if l and l.strip()]
    if any(normalize(l).strip() in place for l in wanted):
        return 1.0, f"Le lieu ({offer['location']}) correspond à vos préférences.", None
    if profile.get("relocate"):
        return 0.5, None, f"Le stage est à {offer['location']} : une mobilité est nécessaire."
    return 0.0, None, f"Le stage est à {offer['location']}, hors de vos lieux souhaités."


def match(profile: dict, offer: dict, semantic: float = 0.0) -> Match:
    """`semantic` est une similarité déjà ramenée entre 0 et 1."""
    wanted = skill_weights(offer)
    skills = match_skills(profile.get("skills", {}), offer)
    total = sum(wanted.values())
    hard = sum(1 for s in wanted if not SKILLS[s].is_soft)
    parts: dict[str, float | None] = {"skills": (sum(s.weight * s.credit for s in skills) + PRIOR * NEUTRAL)
                                      / (total + PRIOR)}
    parts["education"], r_edu, w_edu = _education(profile, offer)
    parts["experience"], r_exp = _experience(profile, wanted)
    parts["preferences"] = _preferences(profile, offer)
    parts["location"], r_loc, w_loc = _location(profile, offer)

    # Un critère sans information est retiré, et son poids est redistribué
    active = {k: WEIGHTS[k] for k, v in parts.items() if v is not None}
    norm = sum(active.values())
    weights = {k: w / norm for k, w in active.items()} if norm else {}
    compat = sum(weights[k] * parts[k] for k in weights)

    acquired = [s.name for s in skills if s.status == "acquired"]
    missing = [s.name for s in skills if s.status == "missing" and not SKILLS[s.name].is_soft]
    reasons = []
    if acquired:
        reasons.append(f"Vous maîtrisez {len(acquired)} des {len(skills)} compétences repérées : "
                       f"{', '.join(acquired[:4])}{'…' if len(acquired) > 4 else ''}.")
    reasons += [r for r in (r_edu, r_exp, r_loc) if r]
    if parts["preferences"] is not None and offer["domain"] in profile.get("domains", []):
        reasons.append(f"« {offer['domain']} » fait partie des domaines que vous visez.")
    warnings = []
    if missing:
        warnings.append(f"Compétences à acquérir : {', '.join(missing[:4])}{'…' if len(missing) > 4 else ''}.")
    warnings += [w for w in (w_edu, w_loc) if w]
    confidence = "élevée" if hard >= 4 and norm >= 0.9 else "moyenne" if hard >= 2 and norm >= 0.6 else "faible"
    if hard < 2:
        warnings.append("L'annonce ne cite aucune compétence technique : ce critère reçoit une valeur neutre de 50 %."
                        if not hard else "L'annonce cite peu de compétences : le score est moins fiable.")

    targets = profile.get("domains") or list(SPECIALTIES.get(profile.get("specialty") or "", {}))[:1]
    domain_fit = min(1.0, sum(offer["domain_probs"].get(d, 0.0) for d in targets)) if targets else 0.0
    ranking = (RANKING["compatibility"] * compat + RANKING["semantic"] * semantic + RANKING["domain"] * domain_fit) * TRUST[confidence]
    return Match(round(100 * compat), parts, weights, skills, reasons, warnings, confidence,
                 semantic, domain_fit, ranking)


def profile_text(profile: dict) -> str:
    """Texte représentant l'étudiant pour la similarité sémantique."""
    skills = [s for s in profile.get("skills", {})]
    return ". ".join(x for x in [
        f"Stage en {', '.join(profile['domains'])}" if profile.get("domains") else "",
        profile.get("specialty", ""), profile.get("objective", ""),
        f"Compétences : {', '.join(skills)}" if skills else "",
        " ".join(profile.get("projects", [])[:3])] if x)

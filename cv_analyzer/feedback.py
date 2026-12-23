"""Évaluation d'un CV par une grille explicite sur 100 points."""
from __future__ import annotations

import re

from preprocessing.skills import SKILLS
from preprocessing.text import normalize

_ACTION = re.compile(r"\b(develop|concu|concevoir|realis|cree|creat|analys|optimis|gere|manag|pilot|automatis|"
                     r"deploy|design|built|led|organis|implement|amelior|redig|anim|coordonn)\w*")
_NUMBER = re.compile(r"\b\d+\s?(%|k\b|users|utilisateurs|clients|personnes|projets|mois|jours|dh\b|mad\b|€|\$)", re.I)


def review_cv(cv: dict) -> dict:
    """Chaque critère renvoie ses points, son maximum et un conseil concret."""
    tech = [s for s in cv["skills"] if not SKILLS[s].is_soft]
    soft = [s for s in cv["skills"] if SKILLS[s].is_soft]
    body = " ".join(cv["experiences"] + cv["projects"])
    actions = len(set(_ACTION.findall(normalize(body))))
    numbers = len(_NUMBER.findall(body))
    contact = bool(cv["email"]) + bool(cv["phone"])
    words = cv["words"]
    criteria = [
        ("Coordonnées", 5 * contact, 10, "Indiquez une adresse e-mail et un numéro de téléphone lisibles."),
        ("Formation", 15 if cv["education"] else 0, 15,
         "Ajoutez une rubrique « Formation » avec le diplôme, l'établissement et les dates."),
        ("Compétences techniques", min(20, 3 * len(tech)), 20,
         "Citez au moins sept compétences ou outils précis que vous savez utiliser."),
        ("Expérience et projets", min(25, 9 * len(cv["experiences"]) + 6 * len(cv["projects"])), 25,
         "Décrivez vos stages et projets académiques : contexte, rôle, outils et résultat."),
        ("Verbes d'action", min(10, 3 * actions), 10,
         "Commencez vos descriptions par un verbe d'action : développer, analyser, concevoir, automatiser."),
        ("Résultats chiffrés", min(8, 4 * numbers), 8,
         "Quantifiez vos réalisations : nombre d'utilisateurs, gain de temps, volume de données."),
        ("Langues", 6 if cv["languages"] else 0, 6, "Précisez vos langues et votre niveau (B1, B2, C1)."),
        ("Savoir-être", min(6, 3 * len(soft)), 6,
         "Mentionnez deux qualités professionnelles et illustrez-les par une situation vécue."),
    ]
    points, maximum = sum(c[1] for c in criteria), sum(c[2] for c in criteria)
    return {"score": round(100 * points / maximum),
            "criteria": [{"label": l, "points": p, "max": m, "advice": a, "ok": p >= 0.7 * m}
                         for l, p, m, a in criteria],
            "length_note": ("Votre CV est très court : développez vos projets." if words < 120 else
                            "Votre CV est long : visez une page pour un stage." if words > 900 else
                            "La longueur du CV est adaptée à une candidature de stage.")}

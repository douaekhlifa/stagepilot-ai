"""Domaines de stage, et correspondance entre les spécialités d'études et ces domaines."""
from __future__ import annotations

import re

from preprocessing.text import normalize

DOMAINS = [
    "Développement logiciel", "Data & IA", "Réseaux, systèmes & sécurité", "Design & création",
    "Marketing & communication", "Commerce & vente", "Finance & comptabilité", "Ressources humaines",
    "Ingénierie & industrie", "Santé & sciences", "Juridique", "Logistique & opérations",
]

# Affinité 0-1 entre une spécialité et les domaines. Table écrite à la main, donc discutable et modifiable.
SPECIALTIES: dict[str, dict[str, float]] = {
    "Génie informatique / Développement": {"Développement logiciel": 1, "Data & IA": .7,
                                           "Réseaux, systèmes & sécurité": .6, "Design & création": .3},
    "Informatique décisionnelle / Data / IA": {"Data & IA": 1, "Développement logiciel": .75,
                                               "Finance & comptabilité": .35, "Réseaux, systèmes & sécurité": .4},
    "Réseaux et cybersécurité": {"Réseaux, systèmes & sécurité": 1, "Développement logiciel": .55, "Data & IA": .4},
    "Design / Multimédia": {"Design & création": 1, "Marketing & communication": .6, "Développement logiciel": .3},
    "Marketing / Communication": {"Marketing & communication": 1, "Commerce & vente": .65, "Design & création": .45,
                                  "Ressources humaines": .3},
    "Commerce / Vente": {"Commerce & vente": 1, "Marketing & communication": .7, "Logistique & opérations": .4},
    "Finance / Comptabilité": {"Finance & comptabilité": 1, "Data & IA": .35, "Commerce & vente": .3,
                               "Logistique & opérations": .3},
    "Ressources humaines": {"Ressources humaines": 1, "Marketing & communication": .35, "Juridique": .35},
    "Génie civil / mécanique / électrique": {"Ingénierie & industrie": 1, "Logistique & opérations": .5,
                                             "Développement logiciel": .25},
    "Génie industriel / Logistique": {"Logistique & opérations": 1, "Ingénierie & industrie": .8,
                                      "Commerce & vente": .25},
    "Biologie / Chimie / Santé": {"Santé & sciences": 1, "Ingénierie & industrie": .3},
    "Droit": {"Juridique": 1, "Ressources humaines": .5, "Finance & comptabilité": .25},
    "Gestion / Management": {"Commerce & vente": .7, "Marketing & communication": .7, "Finance & comptabilité": .7,
                             "Ressources humaines": .7, "Logistique & opérations": .7},
}

LEVELS = ["Bac", "Bac+1", "Bac+2", "Bac+3", "Bac+4", "Bac+5", "Doctorat"]
YEARS = {"Bac": 0, "Bac+1": 1, "Bac+2": 2, "Bac+3": 3, "Bac+4": 4, "Bac+5": 5, "Doctorat": 8}

_TERMS = {
    "Informatique décisionnelle / Data / IA": r"data|donnees|decisionnel|intelligence artificielle|\bia\b|\bidd\b|machine",
    "Réseaux et cybersécurité": r"reseau|network|cyber|securite|telecom",
    "Génie informatique / Développement": r"informatique|developpement|logiciel|software|computer|web",
    "Design / Multimédia": r"design|multimedia|graphi|audiovisuel",
    "Marketing / Communication": r"marketing|communication|journalis|media",
    "Finance / Comptabilité": r"financ|compta|account|banque|audit",
    "Ressources humaines": r"ressources humaines|human resources|\brh\b",
    "Génie industriel / Logistique": r"industriel|logisti|supply|qualite",
    "Génie civil / mécanique / électrique": r"civil|mecani|electri|electro|energ|btp",
    "Biologie / Chimie / Santé": r"biolog|chimi|sante|medec|pharma|agro",
    "Droit": r"\bdroit\b|jurid|\blaw\b",
    "Commerce / Vente": r"commerc|vente|sales",
    "Gestion / Management": r"gestion|management|business|econom",
}


def guess_specialty(text: str) -> str | None:
    norm = normalize(text)
    return next((name for name, p in _TERMS.items() if re.search(p, norm)), None)

"""Simulateur d'entretien : questions adaptées à l'offre et évaluation structurée des réponses.

L'évaluation combine une grille explicite (longueur, exemple, action, résultat) et la similarité sémantique
entre la réponse et les points attendus. Elle mesure la structure et la pertinence, pas l'exactitude technique.
"""
from __future__ import annotations

import re

from preprocessing.skills import SKILLS, count_skills
from preprocessing.text import normalize
from recommendation.embeddings import encode
from recommendation.matching import Match

# Compétence -> (question, points attendus)
TECH = {
    "Python": ("Quelle différence faites-vous entre une liste et un dictionnaire en Python, et quand choisir l'un ou l'autre ?",
               ["une liste est ordonnée et accessible par indice", "un dictionnaire associe des clés à des valeurs",
                "la recherche par clé dans un dictionnaire est rapide"]),
    "Java": ("Expliquez la différence entre une interface et une classe abstraite en Java.",
             ["une interface définit un contrat de méthodes", "une classe abstraite peut contenir un état et du code commun",
              "une classe implémente plusieurs interfaces mais hérite d'une seule classe"]),
    "JavaScript": ("Comment JavaScript gère-t-il les opérations asynchrones ?",
                   ["les promesses et async await", "la boucle d'événements", "la gestion des erreurs avec try catch"]),
    "TypeScript": ("Qu'apporte TypeScript par rapport à JavaScript dans un projet d'équipe ?",
                   ["le typage statique détecte les erreurs avant l'exécution", "les interfaces documentent le code",
                    "l'autocomplétion et le refactoring sont plus sûrs"]),
    "React": ("Qu'est-ce que l'état d'un composant React et comment le partager entre composants ?",
              ["useState conserve des données entre les rendus", "remonter l'état dans le composant parent",
               "utiliser les props ou un contexte"]),
    "Angular": ("À quoi servent les services et l'injection de dépendances dans Angular ?",
                ["un service partage la logique et les données entre composants",
                 "l'injection de dépendances fournit les instances", "le code devient plus facile à tester"]),
    "Node.js": ("Pourquoi Node.js convient-il aux applications qui font beaucoup d'entrées et sorties ?",
                ["les opérations non bloquantes", "la boucle d'événements sur un seul thread",
                 "de nombreuses requêtes simultanées"]),
    "HTML": ("Pourquoi utiliser des balises HTML sémantiques ?",
             ["elles améliorent l'accessibilité", "elles aident le référencement", "elles structurent le contenu"]),
    "CSS": ("Comment rendez-vous une page adaptée au mobile en CSS ?",
            ["les media queries", "flexbox et grid", "des unités relatives"]),
    "SQL": ("Quelle est la différence entre INNER JOIN et LEFT JOIN ?",
            ["inner join garde les lignes présentes dans les deux tables",
             "left join conserve toutes les lignes de la table de gauche", "les valeurs absentes deviennent null"]),
    "Excel": ("Comment analyseriez-vous dans Excel un fichier de plusieurs milliers de ventes ?",
              ["nettoyer les doublons et les erreurs", "utiliser un tableau croisé dynamique",
               "présenter le résultat dans un graphique"]),
    "Power BI": ("Comment construisez-vous un tableau de bord Power BI utile à un décideur ?",
                 ["identifier la question et les indicateurs clés", "modéliser et nettoyer les données",
                  "choisir des visuels lisibles et des filtres"]),
    "Machine Learning": ("Comment détectez-vous et corrigez-vous le surapprentissage d'un modèle ?",
                         ["comparer les performances d'entraînement et de validation",
                          "utiliser la régularisation ou plus de données", "la validation croisée"]),
    "Deep Learning": ("Dans quel cas préférez-vous un Transformer à un LSTM ?",
                      ["l'attention capture les dépendances longues", "le calcul est parallélisable",
                       "il faut assez de données ou un modèle pré-entraîné"]),
    "NLP": ("Quelles étapes suivez-vous pour préparer un texte avant l'entraînement d'un modèle ?",
            ["nettoyer et normaliser le texte", "tokeniser", "convertir en vecteurs ou en identifiants avec padding"]),
    "Statistiques": ("Que signifie une p-value et quelles sont ses limites ?",
                     ["probabilité d'observer un résultat aussi extrême sous l'hypothèse nulle",
                      "elle ne mesure pas l'importance de l'effet", "elle dépend de la taille de l'échantillon"]),
    "Git": ("Comment gérez-vous un conflit de fusion dans Git ?",
            ["identifier les fichiers en conflit", "choisir ou combiner les modifications avec l'équipe",
             "tester puis valider la fusion"]),
    "Docker": ("Quel problème Docker résout-il dans une équipe ?",
               ["un environnement identique partout", "une image contient l'application et ses dépendances",
                "un déploiement reproductible"]),
    "Cybersécurité": ("Comment protégeriez-vous une application contre une injection SQL ?",
                      ["utiliser des requêtes préparées", "valider les entrées", "limiter les droits de la base de données"]),
    "Réseaux": ("Un poste n'accède plus à Internet : quelle est votre démarche de diagnostic ?",
                ["vérifier la connexion physique et l'adresse IP", "tester la passerelle avec ping", "contrôler le DNS"]),
    "Figma": ("Comment organisez-vous vos fichiers Figma pour travailler avec des développeurs ?",
              ["utiliser des composants et des styles", "nommer et structurer les écrans",
               "documenter les états et les espacements"]),
    "UX/UI": ("Racontez comment vous passez d'un besoin utilisateur à une interface.",
              ["interroger ou observer les utilisateurs", "réaliser des maquettes et un prototype",
               "tester puis améliorer"]),
    "Réseaux sociaux": ("Comment mesurez-vous la réussite d'une campagne sur les réseaux sociaux ?",
                        ["fixer un objectif avant la campagne", "suivre l'engagement, la portée et les conversions",
                         "comparer et ajuster les contenus"]),
    "SEO": ("Quelles actions mèneriez-vous pour améliorer le référencement d'un site ?",
            ["rechercher les mots clés", "améliorer le contenu et les balises", "optimiser la vitesse et les liens"]),
    "Comptabilité": ("Expliquez le lien entre le bilan et le compte de résultat.",
                     ["le bilan présente le patrimoine à une date", "le compte de résultat couvre une période",
                      "le résultat net rejoint les capitaux propres"]),
    "Analyse financière": ("Quels indicateurs regardez-vous en premier pour juger la santé d'une entreprise ?",
                           ["la rentabilité et les marges", "l'endettement et la trésorerie",
                            "l'évolution dans le temps et la comparaison au secteur"]),
    "Recrutement": ("Comment présélectionnez-vous des candidats de façon équitable ?",
                    ["définir des critères avant de lire les CV", "poser les mêmes questions à tous",
                     "justifier chaque décision"]),
    "Gestion de projet": ("Un projet prend du retard : comment réagissez-vous ?",
                          ["identifier la cause", "redéfinir les priorités et le planning",
                           "informer l'équipe et les parties prenantes"]),
    "Vente": ("Un client juge votre offre trop chère : que répondez-vous ?",
              ["écouter et reformuler l'objection", "mettre en avant la valeur", "proposer une alternative adaptée"]),
    "Logistique": ("Comment réduiriez-vous les ruptures de stock ?",
                   ["analyser la demande et les délais", "définir un stock de sécurité", "suivre les fournisseurs"]),
    "AutoCAD": ("Comment vérifiez-vous un plan avant de le transmettre ?",
                ["contrôler les cotes et les tolérances", "respecter les normes et les calques", "faire relire le plan"]),
}

STAR = ["décrire le contexte et l'objectif", "expliquer mon action personnelle", "donner le résultat obtenu"]
_ACTION = re.compile(r"\bj'?\s?(ai|avais|etais)?\s?\w*(e|i|u|ais|is)\b|\bje\b|\bnous\b")
_EXAMPLE = re.compile(r"\b(par exemple|lors de|pendant|dans mon|dans le cadre|projet|stage|un jour|l'annee|quand|"
                      r"une fois|au cours)\b")
_RESULT = re.compile(r"\b(resultat|permis|ameliore|reduit|augmente|obtenu|reussi|appris|gagne|livre|finalement|ainsi|"
                     r"grace|donc)\b|\d+\s?%|\b\d{2,}\b")


def build_questions(offer: dict | None, profile: dict, match: Match | None, count: int = 6) -> list[dict]:
    title = offer["title"] if offer else profile.get("specialty") or "votre domaine"
    company = offer["company"] if offer else None
    specialty = profile.get("specialty") or "votre formation"
    questions = [{"type": "Présentation", "skill": None,
                  "question": f"Présentez-vous en deux minutes, en reliant votre parcours en {specialty} "
                              f"au poste « {title} ».",
                  "expected": ["ma formation et ma spécialité", "mes projets et expériences en lien avec le poste",
                               "ma motivation pour ce stage"], "star": False}]
    wanted = [s.name for s in match.skills if not SKILLS[s.name].is_soft] if match else \
        [s for s in profile.get("skills", {}) if not SKILLS[s].is_soft]
    technical = [s for s in wanted if s in TECH]
    generic = [s for s in wanted if s not in TECH]
    for s in technical[: max(2, count - 4)]:
        q, expected = TECH[s]
        questions.append({"type": "Technique", "skill": s, "question": q, "expected": expected, "star": False})
    for s in generic[: max(0, count - 2 - len(questions))]:
        questions.append({"type": "Technique", "skill": s, "star": True, "expected": STAR + [f"utiliser {s}"],
                          "question": f"L'offre demande la compétence « {s} ». Racontez une situation où vous l'avez "
                                      f"utilisée, ou comment vous l'apprendriez."})
    missing = [s.name for s in match.skills if s.status == "missing" and not SKILLS[s.name].is_soft] if match else []
    if missing and len(questions) < count:
        questions.append({"type": "Écart de compétence", "skill": missing[0], "star": False,
                          "question": f"Vous ne mentionnez pas {missing[0]} dans votre profil. Comment comptez-vous "
                                      f"devenir opérationnel rapidement ?",
                          "expected": ["reconnaître honnêtement la lacune", "présenter un plan d'apprentissage concret",
                                       "s'appuyer sur une compétence proche ou un apprentissage réussi"]})
    behaviour = [("Parlez-moi d'une difficulté rencontrée dans un projet d'équipe et de la façon dont vous l'avez résolue.", STAR),
                 (f"Pourquoi souhaitez-vous rejoindre {company} ?" if company else "Que recherchez-vous dans ce stage ?",
                  ["un intérêt précis pour l'entreprise ou ses missions", "un lien avec mon objectif professionnel",
                   "ce que je peux apporter"]),
                 ("Décrivez un projet dont vous êtes fier et votre contribution personnelle.", STAR)]
    for q, expected in behaviour:
        if len(questions) >= count:
            break
        questions.append({"type": "Motivation" if "souhaitez" in q or "recherchez" in q else "Comportement",
                          "skill": None, "question": q, "expected": expected, "star": expected is STAR})
    return questions[:count]


def evaluate(question: dict, answer: str) -> dict:
    """Note sur 100 avec le détail des critères."""
    norm = normalize(answer)
    words = re.findall(r"\w+", norm)
    n = len(words)
    if n < 5 or len(set(words)) < 4:
        return {"score": 0, "criteria": [], "covered": [], "missing": question["expected"],
                "strengths": [], "advice": ["Votre réponse est trop courte pour être évaluée. Visez au moins 50 mots."]}
    length = min(1.0, n / 50) if n <= 220 else max(0.5, 1 - (n - 220) / 400)
    parts = [p.strip() for p in re.split(r"[.!?;\n]+", answer) if len(p.split()) >= 3] or [answer]
    vec = encode(parts + [answer])
    ref = encode(question["expected"])
    topic = encode([question["question"]])[0]
    # Les cosinus E5 vont d'environ 0,78 (sans rapport) à 0,90 (même idée)
    cos = (ref @ vec.T).max(1)
    points = [min(1.0, max(0.0, (float(c) - 0.81) / 0.075)) for c in cos]
    on_topic = min(1.0, max(0.0, (float(vec[-1] @ topic) - 0.78) / 0.08))
    if on_topic < 0.2:  # réponse sans rapport avec la question : les rapprochements sont fortuits
        points = [0.0] * len(points)
    coverage = sum(points) / len(points)
    structure = [bool(_EXAMPLE.search(norm)), bool(_ACTION.search(norm)), bool(_RESULT.search(norm))]
    weights = (0.15, 0.40, 0.15, 0.30) if question["star"] else (0.15, 0.55, 0.20, 0.10)
    values = (length, coverage, on_topic, sum(structure) / 3)
    score = round(100 * sum(w * v for w, v in zip(weights, values)))
    covered = [e for e, p in zip(question["expected"], points) if p >= 0.5]
    missing = [e for e, p in zip(question["expected"], points) if p < 0.5]
    strengths, advice = [], []
    if covered:
        strengths.append(f"Votre réponse aborde : {' ; '.join(covered)}.")
    if all(structure):
        strengths.append("Elle suit une structure claire : contexte, action et résultat.")
    if question["skill"] and question["skill"] in count_skills(answer):
        strengths.append(f"Vous citez explicitement {question['skill']}.")
    if on_topic < 0.2:
        advice.append("Votre réponse semble s'éloigner de la question. Reformulez-la avant de répondre.")
    if missing:
        advice.append(f"À développer : {' ; '.join(missing)}.")
    if n < 40:
        advice.append(f"Votre réponse compte {n} mots. Visez 50 à 150 mots pour être convaincant.")
    elif n > 220:
        advice.append("Votre réponse est longue. Gardez l'essentiel en moins de deux minutes à l'oral.")
    if question["star"] and not structure[0]:
        advice.append("Ajoutez une situation vécue : « Dans le cadre de mon projet… ».")
    if question["star"] and not structure[2]:
        advice.append("Terminez par un résultat concret, si possible chiffré.")
    labels = ("Développement", "Points attendus", "Lien avec la question", "Structure")
    return {"score": score, "criteria": [{"label": l, "value": round(100 * v), "weight": w}
                                         for l, v, w in zip(labels, values, weights)],
            "covered": covered, "missing": missing, "strengths": strengths, "advice": advice}

"""Étiquetage faible : le domaine est déduit de l'INTITULÉ du poste par des règles.

Le modèle, lui, ne lit que la DESCRIPTION, dont l'intitulé est retiré (voir `mask_title`).
Il doit donc apprendre le domaine à partir du contenu, et non recopier les règles.
"""
from __future__ import annotations

import re

from preprocessing.text import normalize

RULES: list[tuple[str, str]] = [
    ("Data & IA", r"data (scien|sci\b|analy|engineer|architect|model|govern|visuali|warehous)|machine learning|\bai\b|"
                  r"artificial intelligence|deep learning|\bnlp\b|computer vision|business intelligence|\bbi (dev|analyst|eng)|"
                  r"analytics|statistician|\bml\b|quantitative (research|analy)|big data"),
    ("Réseaux, systèmes & sécurité", r"network (eng|admin|tech|arch|analy|spec|secur|oper)|cyber|information security|"
                                     r"security (analyst|engineer|architect)|system(s)? admin|database admin|help ?desk|"
                                     r"\bit (support|tech|spec|admin|intern|manager|system)|desktop support|"
                                     r"infrastructure eng|cloud (eng|arch|admin)|site reliability|information technology"),
    ("Développement logiciel", r"software|developer|\bdeveloppeur|full.?stack|front.?end|back.?end|web dev|(?<!cnc )programmer|computer science|"
                               r"devops|\bqa (eng|auto|test)|mobile (eng|dev|app)|\b(java|python|\.net|react|ios|android)\b"),
    ("Design & création", r"\bgraphics? |\bux\b|\bui\b|user experience|product designer|visual design|web designer|animator|"
                          r"illustrator|video (edit|prod)|videograph|photograph|art director|creative (dir|des|intern)|"
                          r"interior design|fashion design|multimedia|motion design|design intern"),
    ("Ressources humaines", r"human resources|(?<![/\d])(?<!per )\bhr\b|recruit|talent (acq|manag|partner)|people (oper|partner)|"
                            r"payroll|benefits (admin|spec|manag|analy)|compensation"),
    ("Juridique", r"attorney|lawyer|paralegal|\blegal\b|counsel\b|\blaw\b|litigation|compliance (off|analy|spec|manag)"),
    ("Marketing & communication", r"marketing|social media|\bseo\b|content (creat|writ|strat|manag|market)|copywrit|"
                                  r"public relations|communications? (intern|spec|manag|coord|assoc|dir|assist)|"
                                  r"brand (manag|strat|assoc)|journalis|editorial|\bpr\b|media (buy|plan|rel|coord)"),
    ("Finance & comptabilité", r"accountant|accounting|financ|audit|\btax\b|bookkeep|controller|treasury|"
                               r"accounts (pay|rec)|actuar|investment|underwrit|credit analy|wealth|\bcpa\b|banker"),
    ("Santé & sciences", r"nurse|\brn\b|\blpn\b|physician|medical|clinical|pharmac|therap|laborator|\blab\b|"
                         r"biolog|chemist|dental|health(care)? (aide|assis|tech)|patient|surgical|(?<!data )(?<!learning )(?<!ai )scientist|"
                         r"veterinar|radiolog|phlebot|research (assoc|assis)|caregiver"),
    ("Logistique & opérations", r"logistic|supply chain|warehouse|procurement|purchas|buyer|inventory|"
                                r"operations (manag|analy|coord|intern|assoc|spec|superv)|truck|driver|shipping|"
                                r"material(s)? (hand|plan|manag)|fulfillment|dispatcher|sourcing"),
    ("Ingénierie & industrie", r"(mechanical|electrical|civil|manufacturing|industrial|process|chemical|structural|"
                               r"quality|project|design|environmental|controls|aerospace|automation|hardware|field|"
                               r"production|maintenance|test|thermal|materials) engineer|"
                               r"(electric|mechan|weld|machin)(ian|ic|er|ist)|\bcad\b|drafter|"
                               r"maintenance tech|engineering|construction|architect"),
    ("Commerce & vente", r"\bsales\b|account (exec|manag)|business develop|retail|store manag|customer success|"
                         r"cashier|merchandis|key account|commercial"),
]
_COMPILED = [(d, re.compile(p)) for d, p in RULES]
_INTERN = re.compile(r"\b(intern|interns|internship|internships|co-?op|stage|stagiaire)\b")
# Intitulés où « intern » n'indique pas un stage étudiant
_NOT_INTERN = re.compile(r"\b(manager|director|supervisor|coordinator|recruiter|specialist|lead) .{0,25}\bintern|"
                         r"intern(ship)? (program )?(manager|director|supervisor|coordinator|recruiter)")


def label_title(title: str) -> str | None:
    """Domaine si exactement une famille de règles correspond, sinon None (cas ambigu écarté)."""
    norm = normalize(title)
    hits = [d for d, p in _COMPILED if p.search(norm)]
    if len(hits) == 1:
        return hits[0]
    # « Software Engineering Intern » : le terme générique « engineering » ne crée pas d'ambiguïté
    if len(hits) == 2 and "Ingénierie & industrie" in hits:
        other = next(h for h in hits if h != "Ingénierie & industrie")
        if other in ("Développement logiciel", "Data & IA", "Réseaux, systèmes & sécurité"):
            return other
    return None


def is_internship(title: str, work_type: str | None, description: str = "") -> bool:
    """Titre explicite, ou type « Internship » confirmé par la description (certains employeurs se trompent)."""
    norm = normalize(title or "")
    if _NOT_INTERN.search(norm):
        return False
    return bool(_INTERN.search(norm)) or (
        work_type == "Internship" and bool(re.search(r"\b(intern|internship|co-?op)\b", normalize(description or ""))))


def mask_title(description: str, title: str) -> str:
    """Retire l'intitulé exact de la description pour limiter la fuite de l'étiquette."""
    base = re.split(r"[,(\-–|/:]", title)[0].strip()
    for t in dict.fromkeys((title.strip(), base)):   # le plus long d'abord, ordre fixe
        if len(t) > 3:
            description = re.sub(re.escape(t), " ", description, flags=re.I)
    return description

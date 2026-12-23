"""Extraction d'informations depuis un CV au format PDF (règles et dictionnaires, sans Deep Learning)."""
from __future__ import annotations

import io
import re

import pdfplumber

from preprocessing.skills import extract_skills
from preprocessing.text import normalize

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 10


class CVError(ValueError):
    """Erreur présentable telle quelle à l'utilisateur."""


SECTIONS = {
    "education": ["formation", "formations", "education", "parcours academique", "etudes", "diplomes", "cursus",
                  "formation academique", "academic background", "parcours scolaire"],
    "experience": ["experience", "experiences", "experience professionnelle", "experiences professionnelles",
                   "work experience", "professional experience", "stages", "stage", "parcours professionnel",
                   "experiences et stages", "emploi"],
    "projects": ["projets", "projet", "projects", "projets academiques", "academic projects", "realisations",
                 "projets realises", "projets personnels", "personal projects"],
    "skills": ["competences", "competences techniques", "skills", "technical skills", "technologies", "outils",
               "competences informatiques", "savoir-faire", "informatique", "hard skills", "soft skills",
               "savoir-etre", "qualites", "atouts"],
    "languages": ["langues", "languages", "langue"],
    "summary": ["profil", "a propos", "a propos de moi", "summary", "about me", "objectif", "resume", "profile",
                "about", "objectif professionnel"],
    "other": ["centres d'interet", "loisirs", "interets", "interests", "hobbies", "contact", "coordonnees",
              "references", "certifications", "certificats", "vie associative", "activites", "informations personnelles",
              "benevolat"],
}
_HEADINGS = {h: key for key, names in SECTIONS.items() for h in names}
LANGUAGES = {"francais": "Français", "french": "Français", "anglais": "Anglais", "english": "Anglais",
             "arabe": "Arabe", "arabic": "Arabe", "espagnol": "Espagnol", "spanish": "Espagnol",
             "allemand": "Allemand", "german": "Allemand", "italien": "Italien", "italian": "Italien",
             "amazigh": "Amazigh", "tamazight": "Amazigh", "berbere": "Amazigh", "chinois": "Chinois",
             "chinese": "Chinois", "portugais": "Portugais", "portuguese": "Portugais"}
_LEVEL = re.compile(r"\b(maternelle?|native?|natif|bilingue|bilingual|courant|fluent|avance|advanced|intermediaire|"
                    r"intermediate|debutant|beginner|notions|professionnel|professional|scolaire|[abc][12])\b")
_DEGREES = [("Doctorat", r"\b(doctorat|phd|ph\.d)\b"),
            ("Bac+5", r"\b(master|ingenieur|m2|m1|mba|msc|cycle d'ingenieur|engineering degree)\b"),
            ("Bac+3", r"\b(licence|bachelor|lp|b\.?sc|undergraduate)\b"),
            ("Bac+2", r"\b(dut|bts|deug|dts|deust|est|associate degree|technicien superieur)\b"),
            ("Bac", r"\b(baccalaureat|bac|high school)\b")]
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+|00)?\d[\d\s().-]{7,17}\d")
_DATE = re.compile(r"\b(19|20)\d{2}\b")


def read_pdf(data: bytes) -> str:
    if not data:
        raise CVError("Le fichier est vide.")
    if len(data) > MAX_BYTES:
        raise CVError("Le fichier dépasse 10 Mo. Exportez une version plus légère.")
    if b"%PDF" not in data[:1024]:
        raise CVError("Ce fichier n'est pas un PDF valide.")
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages) > MAX_PAGES:
                raise CVError(f"Ce document compte plus de {MAX_PAGES} pages. Importez uniquement votre CV.")
            text = "\n".join(_page_text(p) for p in pdf.pages)
    except CVError:
        raise
    except Exception as e:
        if "password" in f"{type(e).__name__} {e!r}".lower():
            raise CVError("Ce PDF est protégé par un mot de passe. Importez une version sans protection.") from e
        raise CVError("Ce PDF est endommagé ou illisible. Réexportez votre CV puis réessayez.") from e
    # pdfplumber écrit « (cid:127) » pour un caractère sans correspondance : une puce en début de ligne, illisible ailleurs
    text = re.sub(r"(?m)^\s*\(cid:\d+\)", "•", text)
    text = re.sub(r"\(cid:\d+\)", "", text)
    if len(re.sub(r"\s", "", text)) < 60:
        raise CVError("Aucun texte exploitable n'a été trouvé. Votre CV est probablement une image scannée : "
                      "exportez-le en PDF depuis Word, Canva ou Google Docs.")
    return text


def _page_text(page) -> str:
    """Lit la page en séparant les deux colonnes quand une gouttière verticale est détectée."""
    words = page.extract_words()
    if not words:
        return ""
    best = None
    lo, hi = int(page.width * 0.25), int(page.width * 0.75)
    for x in range(lo, hi, 4):
        crossing = sum(1 for w in words if w["x0"] < x < w["x1"])
        left = sum(1 for w in words if w["x1"] <= x)
        right = len(words) - left - crossing
        if crossing <= len(words) * 0.015 and min(left, right) > len(words) * 0.18:
            # Une vraie gouttière est large : on mesure l'espace libre autour de x
            near = sum(1 for w in words if w["x0"] < x + 7 and w["x1"] > x - 7)
            if best is None or near < best[0]:
                best = (near, x)
    if best and best[0] <= len(words) * 0.03:
        x = best[1]
        parts = [page.crop((page.bbox[0], page.bbox[1], page.bbox[0] + x, page.bbox[3])),
                 page.crop((page.bbox[0] + x, page.bbox[1], page.bbox[2], page.bbox[3]))]
        return "\n".join(p.extract_text() or "" for p in parts)
    return page.extract_text() or ""


def _heading(line: str) -> str | None:
    key = re.sub(r"[^a-z' -]", "", normalize(line)).strip(" -")
    key = re.sub(r"\s+", " ", key)
    if key in _HEADINGS:
        return _HEADINGS[key]
    if len(key.split()) <= 5 and (line.isupper() or line.rstrip().endswith(":")):
        for h, section in _HEADINGS.items():
            if re.search(rf"\b{re.escape(h)}\b", key):
                return section
    return None


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        found = _heading(line)
        if found:
            current = found
            sections.setdefault(current, [])
        elif re.match(r"^(langues|languages)\s*:", normalize(line)):
            sections.setdefault("languages", []).append(line.split(":", 1)[1])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def _name(sections: dict, text: str) -> str:
    candidates = sections["header"][:8] or [l.strip() for l in text.splitlines()[:8]]
    for line in candidates:
        line = re.sub(r"^(nom|name)\s*:\s*", "", line, flags=re.I).strip()
        words = line.split()
        if (2 <= len(words) <= 4 and not re.search(r"[\d@:/|,]", line)
                and all(re.match(r"^[A-ZÀ-Ý][\w'’.-]*$", w) for w in words)
                and not re.search(r"\b(cv|curriculum|etudiant|student|developpeu|engineer|ingenieur|stage|intern|"
                                  r"data|web|licence|master|universite|ecole|marketing|designer)", normalize(line))
                and not extract_skills(line)):
            return line.title() if line.isupper() else line
    return ""


def _entries(lines: list[str]) -> list[str]:
    """Regroupe les lignes en entrées : une date ou une puce de premier niveau ouvre une entrée."""
    entries: list[str] = []
    dated = any(_DATE.search(l) for l in lines)
    for line in lines:
        bullet = bool(re.match(r"^[•\-–▪●*◦]\s*", line))
        clean = re.sub(r"^[•\-–▪●*◦]\s*", "", line).strip()
        if not clean:
            continue
        starts = (bool(_DATE.search(clean)) if dated else (bullet or clean[:1].isupper()))
        if starts or not entries:
            entries.append(clean)
        else:
            entries[-1] += (" · " if bullet else " ") + clean
    return entries[:12]


def _languages(sections: dict, text: str) -> list[str]:
    scope = " \n".join(sections.get("languages", [])) or text
    norm = normalize(scope)
    found: dict[str, str] = {}
    hits = [m for m in re.finditer(r"[a-z]+", norm) if m.group() in LANGUAGES]
    for i, m in enumerate(hits):
        label = LANGUAGES[m.group()]
        end = hits[i + 1].start() if i + 1 < len(hits) else m.end() + 40
        level = _LEVEL.search(norm[m.end(): min(end, m.end() + 40)]) if sections.get("languages") else None
        if label not in found:
            found[label] = label + (f" ({level.group().upper() if len(level.group()) == 2 else level.group()})"
                                    if level else "")
    return list(found.values())


def _degree(lines: list[str]) -> str | None:
    norm = normalize(" ".join(lines))
    return next((label for label, pattern in _DEGREES if re.search(pattern, norm)), None)


def analyze_text(text: str) -> dict:
    sections = split_sections(text)
    email, phone = _EMAIL.search(text), _PHONE.search(_EMAIL.sub(" ", text))
    education = _entries(sections.get("education", []))
    return {
        "name": _name(sections, text), "email": email.group() if email else "",
        "phone": phone.group().strip() if phone else "",
        "level": _degree(sections.get("education", [])), "education": education,
        "skills": extract_skills(text), "languages": _languages(sections, text),
        "experiences": _entries(sections.get("experience", [])),
        "projects": _entries(sections.get("projects", [])),
        "summary": " ".join(sections.get("summary", []))[:600],
        "sections": [k for k in sections if k not in ("header", "other")],
        "words": len(text.split()), "text": text,
    }


def analyze_pdf(data: bytes) -> dict:
    return analyze_text(read_pdf(data))

"""Choix du classifieur de domaine, à partir des scores de validation enregistrés."""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np

from models.inference import ART, REPORTS, EmbeddingHead, domain_model
from preprocessing.text import normalize
from recommendation.embeddings import encode

NAMES = {"tfidf": "TF-IDF + régression logistique", "bilstm": "BiLSTM + attention",
         "transformer": "Transformer entraîné de zéro", "e5_head": "E5 multilingue + tête neuronale"}
DEEP = ("bilstm", "transformer", "e5_head")
_FRENCH = set("le la les des une nous vous est sont avec pour dans sur au aux du et recherche entreprise".split())


@lru_cache(maxsize=1)
def reports() -> dict[str, dict]:
    out = {}
    for kind in NAMES:
        path = REPORTS / f"domain_{kind}.json"
        if path.exists():
            out[kind] = json.loads(path.read_text(encoding="utf-8"))
    return out


def selected() -> str:
    """Meilleur modèle profond en F1 macro de validation."""
    r = reports()
    return max((k for k in DEEP if k in r), key=lambda k: r[k]["results"]["val"]["f1"])


@lru_cache(maxsize=1)
def multilingual_head() -> EmbeddingHead:
    return EmbeddingHead(ART / "domain_e5")


def is_french(text: str) -> bool:
    words = normalize(text).split()
    return bool(words) and sum(w in _FRENCH for w in words) / len(words) > 0.08


def predict_domains(texts: list[str]) -> np.ndarray:
    kind = selected()
    if kind == "e5_head":
        return multilingual_head().from_vectors(encode(texts, "passage", 192))
    return domain_model(kind).predict(texts)


def classify_domain(text: str) -> dict[str, float]:
    """Le corpus est en anglais : un texte français passe par le modèle multilingue."""
    if is_french(text):
        head = multilingual_head()
        return dict(zip(head.labels, map(float, head.from_vectors(encode([text], "passage", 192))[0])))
    from recommendation.domains import DOMAINS
    return dict(zip(DOMAINS, map(float, predict_domains([text])[0])))

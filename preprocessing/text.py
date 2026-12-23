"""Pipeline NLP : nettoyage, normalisation, tokenisation, vocabulaire et padding."""
from __future__ import annotations

import html
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Iterable

import numpy as np

PAD, UNK = "<pad>", "<unk>"

_URL = re.compile(r"(https?://\S+|www\.\S+)", re.I)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_TAG = re.compile(r"<[^>]{1,200}>")
_SPACE = re.compile(r"\s+")
# On conserve les symboles utiles aux noms de technologies : c++, c#, .net, node.js
_TOKEN = re.compile(r"\.net\b|c\+\+|c#|[a-z]+(?:\.js)\b|[a-z]+(?:'[a-z]+)?|\d+")


def clean_text(text: str | None) -> str:
    """Retire balises HTML, URL et e-mails, puis réduit les espaces. La casse est conservée."""
    if not isinstance(text, str):
        return ""
    text = html.unescape(text)
    text = _TAG.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _EMAIL.sub(" ", text)
    return _SPACE.sub(" ", text).strip()


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize(text: str) -> str:
    """Minuscules, apostrophes unifiées et accents retirés."""
    text = text.replace("’", "'").replace("‘", "'").replace("œ", "oe")
    return strip_accents(text.lower())


def tokenize(text: str) -> list[str]:
    """Découpe un texte en mots. Les nombres deviennent un jeton unique <num>."""
    return ["<num>" if t.isdigit() else t for t in _TOKEN.findall(normalize(clean_text(text)))]


class Vocabulary:
    """Table mot -> identifiant, apprise uniquement sur le jeu d'entraînement."""

    def __init__(self, itos: list[str]):
        self.itos = itos
        self.stoi = {t: i for i, t in enumerate(itos)}

    @classmethod
    def build(cls, docs: Iterable[list[str]], max_size: int = 20000, min_freq: int = 2) -> "Vocabulary":
        counts: Counter[str] = Counter()
        for doc in docs:
            counts.update(doc)
        # Tri par fréquence puis alphabétique : résultat identique à chaque exécution.
        kept = sorted((t for t, c in counts.items() if c >= min_freq), key=lambda t: (-counts[t], t))
        return cls([PAD, UNK] + kept[: max_size - 2])

    def __len__(self) -> int:
        return len(self.itos)

    def encode(self, tokens: list[str], max_len: int) -> list[int]:
        return [self.stoi.get(t, 1) for t in tokens[:max_len]]

    def save(self, path: Path) -> None:
        Path(path).write_text(json.dumps(self.itos, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Vocabulary":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))


def pad_sequences(seqs: list[list[int]], max_len: int) -> tuple[np.ndarray, np.ndarray]:
    """Complète les séquences avec 0. Renvoie la matrice et les longueurs réelles."""
    out = np.zeros((len(seqs), max_len), dtype=np.int64)
    lengths = np.ones(len(seqs), dtype=np.int64)
    for i, seq in enumerate(seqs):
        seq = seq[:max_len]
        out[i, : len(seq)] = seq
        lengths[i] = max(1, len(seq))
    return out, lengths

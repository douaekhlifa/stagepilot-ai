"""Chargement des modèles entraînés et prédiction."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
from torch import nn

from models.architectures import build_model
from preprocessing.text import Vocabulary, pad_sequences, tokenize
from recommendation.embeddings import encode

ROOT = Path(__file__).resolve().parent.parent
ART, REPORTS = ROOT / "models/artifacts", ROOT / "evaluation/reports"


class SequenceModel:
    """BiLSTM ou Transformer entraîné depuis zéro, avec son vocabulaire."""

    def __init__(self, folder: Path):
        cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        self.labels, self.max_len, self.kind = cfg["labels"], cfg["max_len"], cfg["kind"]
        self.vocab = Vocabulary.load(folder / "vocab.json")
        self.model = build_model(cfg["kind"], len(self.vocab), len(self.labels), **cfg["params"])
        self.model.load_state_dict(torch.load(folder / "model.pt", map_location="cpu", weights_only=True))
        self.model.eval()

    def predict(self, texts: list[str]) -> np.ndarray:
        x, n = pad_sequences([self.vocab.encode(tokenize(t), self.max_len) for t in texts], self.max_len)
        with torch.inference_mode():
            return self.model(torch.from_numpy(x), torch.from_numpy(n)).softmax(-1).numpy()

    def coverage(self, text: str) -> float:
        """Part des mots connus du vocabulaire. Une valeur basse signale un texte hors distribution."""
        tokens = tokenize(text)[: self.max_len]
        return float(np.mean([t in self.vocab.stoi for t in tokens])) if tokens else 0.0


class EmbeddingHead:
    """Tête neuronale entraînée sur les embeddings du Transformer pré-entraîné E5 (gelé)."""

    def __init__(self, folder: Path):
        cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        self.labels, self.kind = cfg["labels"], "e5_head"
        saved = torch.load(folder / "model.pt", map_location="cpu", weights_only=True)
        self.mean, self.std, state = saved["mean"], saved["std"], saved["state"]
        hidden = state["1.weight"].shape[0]
        self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(384, hidden), nn.GELU(), nn.Dropout(0.3),
                                  nn.Linear(hidden, len(self.labels)))
        self.head.load_state_dict(state)
        self.head.eval()

    def from_vectors(self, vectors: np.ndarray) -> np.ndarray:
        with torch.inference_mode():
            x = (torch.from_numpy(np.asarray(vectors, dtype=np.float32)) - self.mean) / self.std
            return self.head(x).softmax(-1).numpy()

    def predict(self, texts: list[str]) -> np.ndarray:
        return self.from_vectors(encode(texts))


@lru_cache(maxsize=4)
def domain_model(kind: str = "bilstm") -> SequenceModel:
    return SequenceModel(ART / f"domain_{kind}")


@lru_cache(maxsize=1)
def intent_model() -> SequenceModel | EmbeddingHead:
    kind = json.loads((REPORTS / "intent.json").read_text(encoding="utf-8"))["selected"]
    return EmbeddingHead(ART / "intent_e5") if kind == "e5_head" else SequenceModel(ART / f"intent_{kind}")

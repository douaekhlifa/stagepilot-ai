"""Entraîne les classifieurs de domaine : TF-IDF (référence), BiLSTM et Transformer.

Usage : python -m training.train_domain [tfidf|bilstm|transformer]   (sans argument : les trois)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from models.architectures import build_model
from preprocessing.labeling import mask_title
from preprocessing.text import Vocabulary, clean_text, pad_sequences, tokenize
from recommendation.domains import DOMAINS
from training.trainer import fit, metrics, predict, set_seed

ROOT = Path(__file__).resolve().parent.parent
DATA, ART, REPORTS = ROOT / "data/processed", ROOT / "models/artifacts", ROOT / "evaluation/reports"
MAX_LEN, VOCAB = 200, 20000
CONFIG = {
    "bilstm": {"params": {"emb": 128, "hidden": 128, "dropout": 0.35}, "epochs": 8, "lr": 3e-3},
    "transformer": {"params": {"emb": 128, "heads": 4, "layers": 2, "max_len": MAX_LEN, "dropout": 0.2},
                    "epochs": 10, "lr": 1e-3},
}


def load():
    df = pd.read_parquet(DATA / "domain_corpus.parquet")
    df["y"] = df.label.map(DOMAINS.index)
    interns = pd.read_parquet(DATA / "internships.parquet").dropna(subset=["rule_domain"])
    interns["text"] = [mask_title(clean_text(d), t)[:3000] for d, t in zip(interns.description, interns.title)]
    interns["y"] = interns.rule_domain.map(DOMAINS.index)
    return {**{s: df[df.split == s] for s in ("train", "val", "test")}, "internships": interns}


def save(name: str, results: dict, history: list, extra: dict) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    payload = {"model": name, "labels": DOMAINS, "history": history, **extra, "results": results}
    (REPORTS / f"domain_{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    for split, m in results.items():
        print(f"[{name}] {split}: accuracy={m['accuracy']:.4f} precision={m['precision']:.4f} "
              f"recall={m['recall']:.4f} F1={m['f1']:.4f}", flush=True)


def run_tfidf(sets) -> None:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    vec = TfidfVectorizer(tokenizer=tokenize, token_pattern=None, lowercase=False, max_features=VOCAB,
                          sublinear_tf=True, min_df=2)
    clf = LogisticRegression(alpha=0.25, max_iter=400, class_weight="balanced")
    clf.fit(vec.fit_transform(sets["train"].text), sets["train"].y)
    save("tfidf", {s: metrics(sets[s].y.to_numpy(), clf.predict(vec.transform(sets[s].text)), DOMAINS)
                   for s in ("val", "test", "internships")}, [], {"config": {"alpha": 0.25, "max_features": VOCAB}})


def run_neural(kind: str, sets) -> None:
    set_seed()
    tokens = {s: [tokenize(t) for t in d.text] for s, d in sets.items()}
    vocab = Vocabulary.build(tokens["train"], VOCAB)
    arrays = {s: (*pad_sequences([vocab.encode(t, MAX_LEN) for t in tokens[s]], MAX_LEN),
                  sets[s].y.to_numpy(dtype=np.int64)) for s in sets}
    cfg = CONFIG[kind]
    model = build_model(kind, len(vocab), len(DOMAINS), **cfg["params"])
    n = sum(p.numel() for p in model.parameters())
    print(f"[{kind}] {n:,} paramètres, vocabulaire {len(vocab):,}", flush=True)
    model, history = fit(model, arrays["train"], arrays["val"], cfg["epochs"], cfg["lr"])
    results = {s: metrics(arrays[s][2], predict(model, *arrays[s][:2]).argmax(1), DOMAINS)
               for s in ("val", "test", "internships")}
    folder = ART / f"domain_{kind}"
    folder.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), folder / "model.pt")
    vocab.save(folder / "vocab.json")
    (folder / "config.json").write_text(json.dumps({"kind": kind, "params": cfg["params"], "labels": DOMAINS,
                                                    "max_len": MAX_LEN}, ensure_ascii=False), encoding="utf-8")
    save(kind, results, history, {"parameters": n, "vocabulary": len(vocab), "config": cfg})


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["tfidf", "bilstm", "transformer"]
    data = load()
    for name in wanted:
        run_tfidf(data) if name == "tfidf" else run_neural(name, data)

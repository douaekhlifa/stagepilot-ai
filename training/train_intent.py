"""Entraîne le classifieur d'intentions du chatbot : BiLSTM, Transformer, et tête neuronale sur embeddings E5.

Usage : python -m training.train_intent
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from chatbot.intents import INTENTS, prepare, test_examples, train_examples
from models.architectures import build_model
from preprocessing.text import Vocabulary, pad_sequences, tokenize
from recommendation.embeddings import encode
from training.trainer import fit, metrics, predict, set_seed

ROOT = Path(__file__).resolve().parent.parent
ART, REPORTS = ROOT / "models/artifacts", ROOT / "evaluation/reports"
MAX_LEN = 24


def split(examples, seed: int = 42):
    """15 % des gabarits en validation : deux variantes d'un même gabarit restent ensemble."""
    rng = np.random.default_rng(seed)
    val = set()
    for intent in INTENTS:
        templates = sorted({t for _, i, t in examples if i == intent})
        val |= set(rng.choice(templates, max(2, round(0.15 * len(templates))), replace=False))
    return [e for e in examples if e[2] not in val], [e for e in examples if e[2] in val]


def main() -> None:
    train, val = split(train_examples())
    test = test_examples()
    sets = {"train": [(prepare(p), i) for p, i, _ in train], "val": [(prepare(p), i) for p, i, _ in val],
            "test": [(prepare(p), i) for p, i in test]}
    y = {s: np.array([INTENTS.index(i) for _, i in d], dtype=np.int64) for s, d in sets.items()}
    print({s: len(d) for s, d in sets.items()})
    report = {"labels": INTENTS, "sizes": {s: len(d) for s, d in sets.items()}, "models": {}}

    tokens = {s: [tokenize(p) for p, _ in d] for s, d in sets.items()}
    vocab = Vocabulary.build(tokens["train"], 3000, min_freq=1)
    arrays = {s: (*pad_sequences([vocab.encode(t, MAX_LEN) for t in tokens[s]], MAX_LEN), y[s]) for s in sets}
    configs = {"bilstm": ({"emb": 96, "hidden": 64, "dropout": 0.4}, 40, 4e-3),
               "transformer": ({"emb": 96, "heads": 4, "layers": 2, "max_len": MAX_LEN, "dropout": 0.2}, 40, 1.5e-3)}
    for kind, (params, epochs, lr) in configs.items():
        set_seed()
        model = build_model(kind, len(vocab), len(INTENTS), **params)
        model, history = fit(model, arrays["train"], arrays["val"], epochs, lr, batch=32, patience=10,
                             log=lambda *a, **k: None)
        report["models"][kind] = {"history": history, "parameters": sum(p.numel() for p in model.parameters()),
                                  "results": {s: metrics(y[s], predict(model, *arrays[s][:2]).argmax(1), INTENTS)
                                              for s in ("val", "test")}}
        folder = ART / f"intent_{kind}"
        folder.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), folder / "model.pt")
        vocab.save(folder / "vocab.json")
        (folder / "config.json").write_text(json.dumps({"kind": kind, "params": params, "labels": INTENTS,
                                                        "max_len": MAX_LEN}, ensure_ascii=False), encoding="utf-8")

    # Apprentissage par transfert : E5 gelé (Transformer pré-entraîné) + tête entraînée ici
    set_seed()
    vectors = {s: encode([p for p, _ in d]) for s, d in sets.items()}
    head = nn.Sequential(nn.Dropout(0.2), nn.Linear(384, 128), nn.GELU(), nn.Dropout(0.3), nn.Linear(128, len(INTENTS)))
    mean, std = vectors["train"].mean(0), vectors["train"].std(0) + 1e-6
    x = {s: torch.from_numpy((v - mean) / std) for s, v in vectors.items()}
    opt = torch.optim.AdamW(head.parameters(), lr=2e-3, weight_decay=0.05)
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.05)
    best, state, history = -1.0, None, []
    for epoch in range(1, 61):
        head.train()
        total = 0.0
        for i in torch.randperm(len(x["train"])).split(32):
            opt.zero_grad()
            loss = loss_fn(head(x["train"][i]), torch.from_numpy(y["train"])[i])
            loss.backward()
            opt.step()
            total += loss.item() * len(i)
        head.eval()
        with torch.inference_mode():
            m = metrics(y["val"], head(x["val"]).argmax(1).numpy(), INTENTS)
        history.append({"epoch": epoch, "train_loss": total / len(x["train"]), "val_accuracy": m["accuracy"],
                        "val_f1": m["f1"]})
        if m["f1"] > best:
            best, state = m["f1"], {k: v.clone() for k, v in head.state_dict().items()}
    head.load_state_dict(state)
    head.eval()
    with torch.inference_mode():
        res = {s: metrics(y[s], head(x[s]).argmax(1).numpy(), INTENTS) for s in ("val", "test")}
        wrong = [(p, i, INTENTS[k]) for (p, i), k in zip(test, head(x["test"]).argmax(1).tolist()) if INTENTS[k] != i]
    report["models"]["e5_head"] = {"history": history, "parameters": sum(p.numel() for p in head.parameters()),
                                   "results": res, "errors": wrong}
    folder = ART / "intent_e5"
    folder.mkdir(parents=True, exist_ok=True)
    torch.save({"state": state, "mean": torch.from_numpy(mean), "std": torch.from_numpy(std)}, folder / "model.pt")
    (folder / "config.json").write_text(json.dumps({"labels": INTENTS}, ensure_ascii=False), encoding="utf-8")

    # Le choix se fait sur la validation, jamais sur le test
    report["selected"] = max(report["models"], key=lambda k: report["models"][k]["results"]["val"]["f1"])
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "intent.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, m in report["models"].items():
        print(k, {s: {n: round(r[n], 4) for n in ("accuracy", "precision", "recall", "f1")}
                  for s, r in m["results"].items()})
    print("Modèle retenu :", report["selected"])
    print(wrong)


if __name__ == "__main__":
    main()

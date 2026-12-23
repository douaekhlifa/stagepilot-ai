"""Apprentissage par transfert : tête neuronale entraînée sur les embeddings E5 gelés du corpus.

Usage : python -m training.embed_corpus puis python -m training.train_domain_e5
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

from recommendation.domains import DOMAINS
from training.train_domain import ART, DATA, load, save
from training.trainer import metrics, set_seed


def main() -> None:
    sets = load()
    saved = np.load(DATA / "corpus_embeddings.npz")
    split = pd.read_parquet(DATA / "domain_corpus.parquet", columns=["split"]).split.to_numpy()
    raw = {s: saved["corpus"][split == s].astype(np.float32) for s in ("train", "val", "test")}
    raw["internships"] = saved["internships"].astype(np.float32)
    y = {s: sets[s].y.to_numpy(dtype=np.int64) for s in raw}
    set_seed()
    mean, std = raw["train"].mean(0), raw["train"].std(0) + 1e-6
    x = {s: torch.from_numpy((v - mean) / std) for s, v in raw.items()}
    head = nn.Sequential(nn.Dropout(0.2), nn.Linear(384, 256), nn.GELU(), nn.Dropout(0.3), nn.Linear(256, len(DOMAINS)))
    counts = np.bincount(y["train"])
    weight = torch.tensor(np.sqrt(counts.sum() / (len(counts) * counts)), dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=weight, label_smoothing=0.05)
    opt = torch.optim.AdamW(head.parameters(), lr=1e-3, weight_decay=0.05)
    ty = torch.from_numpy(y["train"])
    best, state, stale, history = -1.0, None, 0, []
    for epoch in range(1, 41):
        head.train()
        total = 0.0
        for i in torch.randperm(len(ty)).split(128):
            opt.zero_grad()
            loss = loss_fn(head(x["train"][i]), ty[i])
            loss.backward()
            opt.step()
            total += loss.item() * len(i)
        head.eval()
        with torch.inference_mode():
            m = metrics(y["val"], head(x["val"]).argmax(1).numpy(), DOMAINS)
        history.append({"epoch": epoch, "train_loss": total / len(ty), "val_accuracy": m["accuracy"], "val_f1": m["f1"]})
        if m["f1"] > best:
            best, state, stale = m["f1"], {k: v.clone() for k, v in head.state_dict().items()}, 0
        elif (stale := stale + 1) >= 6:
            break
    head.load_state_dict(state)
    head.eval()
    with torch.inference_mode():
        results = {s: metrics(y[s], head(x[s]).argmax(1).numpy(), DOMAINS) for s in ("val", "test", "internships")}
    folder = Path(ART) / "domain_e5"
    folder.mkdir(parents=True, exist_ok=True)
    torch.save({"state": state, "mean": torch.from_numpy(mean), "std": torch.from_numpy(std)}, folder / "model.pt")
    (folder / "config.json").write_text(json.dumps({"labels": DOMAINS}, ensure_ascii=False), encoding="utf-8")
    save("e5_head", results, history, {"parameters": sum(p.numel() for p in head.parameters()),
                                       "config": {"base": "multilingual-e5-small (gelé)", "max_len": 192}})


if __name__ == "__main__":
    main()

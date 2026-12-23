"""Boucle d'entraînement commune aux modèles PyTorch, reproductible et sans GPU."""
from __future__ import annotations

import copy
import random
import time

import numpy as np
import torch
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from torch import nn


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def predict(model: nn.Module, x: np.ndarray, lengths: np.ndarray, batch: int = 256) -> np.ndarray:
    """Probabilités de chaque classe."""
    model.eval()
    order = np.argsort(lengths, kind="stable")
    out = None
    with torch.inference_mode():
        for s in range(0, len(x), batch):
            i = order[s: s + batch]
            p = model(torch.from_numpy(x[i]), torch.from_numpy(lengths[i])).softmax(-1).numpy()
            if out is None:
                out = np.zeros((len(x), p.shape[1]), dtype=np.float32)
            out[i] = p
    return out


def fit(model: nn.Module, train, val, epochs: int, lr: float, batch: int = 64, patience: int = 2,
        weight_decay: float = 0.01, smoothing: float = 0.05, seed: int = 42, log=print) -> tuple[nn.Module, list[dict]]:
    """AdamW + OneCycle, perte pondérée par classe, arrêt anticipé sur le F1 macro de validation."""
    set_seed(seed)
    x, lengths, y = train
    counts = np.bincount(y, minlength=int(y.max()) + 1)
    # Racine carrée : corrige le déséquilibre sans sur-pondérer les petites classes
    weights = torch.tensor(np.sqrt(counts.sum() / (len(counts) * np.maximum(counts, 1))), dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=weights, label_smoothing=smoothing)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    steps = int(np.ceil(len(x) / batch))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps * epochs, pct_start=0.15)
    rng = np.random.default_rng(seed)
    best, best_state, stale, history = -1.0, None, 0, []
    for epoch in range(1, epochs + 1):
        start = time.time()
        model.train()
        # Lots de longueurs proches (moins de padding), ordre des lots mélangé
        order = rng.permutation(len(x))
        chunks = [c[np.argsort(lengths[c])] for c in np.array_split(order, max(1, len(x) // (batch * 50)))]
        order = np.concatenate(chunks)
        batches = [order[s: s + batch] for s in range(0, len(order), batch)]
        rng.shuffle(batches)
        total = 0.0
        for i in batches:
            opt.zero_grad()
            loss = loss_fn(model(torch.from_numpy(x[i]), torch.from_numpy(lengths[i])), torch.from_numpy(y[i]))
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            if sched.last_epoch < sched.total_steps - 1:
                sched.step()
            total += loss.item() * len(i)
        pred = predict(model, val[0], val[1]).argmax(1)
        row = {"epoch": epoch, "train_loss": total / len(x), "val_accuracy": float(accuracy_score(val[2], pred)),
               "val_f1": float(f1_score(val[2], pred, average="macro")), "seconds": round(time.time() - start, 1)}
        history.append(row)
        log(" | ".join(f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()), flush=True)
        if row["val_f1"] > best:
            best, best_state, stale = row["val_f1"], copy.deepcopy(model.state_dict()), 0
        else:
            stale += 1
            if stale >= patience:
                break
    model.load_state_dict(best_state)
    return model, history


def metrics(y: np.ndarray, pred: np.ndarray, labels: list[str]) -> dict:
    """Accuracy, précision, rappel et F1 (macro et par classe) avec matrice de confusion."""
    ids = list(range(len(labels)))
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=ids, zero_division=0)
    mp, mr, mf, _ = precision_recall_fscore_support(y, pred, labels=ids, average="macro", zero_division=0)
    return {"accuracy": float(accuracy_score(y, pred)), "precision": float(mp), "recall": float(mr), "f1": float(mf),
            "support": int(len(y)),
            "per_class": {l: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(n[i])}
                          for i, l in enumerate(labels)},
            "confusion": confusion_matrix(y, pred, labels=ids).tolist()}

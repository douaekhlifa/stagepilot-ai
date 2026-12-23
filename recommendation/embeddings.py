"""Embeddings multilingues (multilingual-e5-small, ONNX int8) pour la similarité sémantique.

Modèle PRÉ-ENTRAÎNÉ par intfloat (licence MIT), utilisé tel quel. Il comprend le français et l'anglais.
"""
from __future__ import annotations

import os
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np

REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
BASE = f"https://huggingface.co/Xenova/multilingual-e5-small/resolve/{REVISION}"
FOLDER = Path(__file__).resolve().parent.parent / "models" / "artifacts" / "e5"
FILES = {"model_int8.onnx": f"{BASE}/onnx/model_int8.onnx", "tokenizer.json": f"{BASE}/tokenizer.json"}


def ensure_files() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        path = FOLDER / name
        if not path.exists():
            tmp = path.with_name(f"{name}.{os.getpid()}.tmp")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(path)


@lru_cache(maxsize=1)
def _load():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    ensure_files()
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.cpu_count() or 1)
    session = ort.InferenceSession(str(FOLDER / "model_int8.onnx"), options, providers=["CPUExecutionProvider"])
    return session, Tokenizer.from_file(str(FOLDER / "tokenizer.json")).compile()


def encode(texts: list[str], kind: str = "query", max_len: int = 256, batch: int = 32) -> np.ndarray:
    """Vecteurs normalisés de dimension 384. `kind` vaut « query » ou « passage » (convention du modèle E5)."""
    session, tokenizer = _load()
    names = {i.name for i in session.get_inputs()}
    encoded = [tokenizer.encode(f"{kind}: {t}").ids for t in texts]
    encoded = [e if len(e) <= max_len else e[: max_len - 1] + e[-1:] for e in encoded]
    out = np.zeros((len(texts), 384), dtype=np.float32)
    order = np.argsort([len(e) for e in encoded])
    for start in range(0, len(texts), batch):
        idx = order[start: start + batch]
        width = max(len(encoded[i]) for i in idx)
        ids = np.ones((len(idx), width), dtype=np.int64)  # 1 = <pad> pour ce tokenizer
        mask = np.zeros_like(ids)
        for row, i in enumerate(idx):
            ids[row, : len(encoded[i])] = encoded[i]
            mask[row, : len(encoded[i])] = 1
        feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        hidden = session.run(None, {k: v for k, v in feed.items() if k in names})[0]
        vec = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        out[idx] = vec / np.linalg.norm(vec, axis=1, keepdims=True)
    return out

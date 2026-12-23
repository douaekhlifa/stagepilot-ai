"""Calcule une fois pour toutes les embeddings E5 du corpus (le modèle E5 reste gelé).

Usage : python -m training.embed_corpus
"""
from pathlib import Path

import numpy as np
import pandas as pd

from preprocessing.labeling import mask_title
from preprocessing.text import clean_text
from recommendation.embeddings import encode

DATA = Path(__file__).resolve().parent.parent / "data/processed"


def main() -> None:
    corpus = pd.read_parquet(DATA / "domain_corpus.parquet")
    interns = pd.read_parquet(DATA / "internships.parquet").dropna(subset=["rule_domain"])
    texts = corpus.text.tolist() + [mask_title(clean_text(d), t)[:3000]
                                    for d, t in zip(interns.description, interns.title)]
    parts = []
    for s in range(0, len(texts), 1024):
        parts.append(encode([t[:1200] for t in texts[s: s + 1024]], "passage", 192).astype(np.float16))
        print(f"{min(s + 1024, len(texts))}/{len(texts)}", flush=True)
    x = np.concatenate(parts)
    np.savez(DATA / "corpus_embeddings.npz", corpus=x[: len(corpus)], internships=x[len(corpus):])


if __name__ == "__main__":
    main()

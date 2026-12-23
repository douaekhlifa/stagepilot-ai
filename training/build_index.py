"""Calcule le domaine prédit et l'embedding de chaque stage, puis écrit le catalogue de l'application.

Usage : python -m training.build_index
"""
from pathlib import Path

import numpy as np
import pandas as pd

from models.selection import predict_domains, selected
from preprocessing.text import clean_text
from recommendation.domains import DOMAINS
from recommendation.embeddings import encode

DATA = Path(__file__).resolve().parent.parent / "data/processed"


def main() -> None:
    df = pd.read_parquet(DATA / "internships.parquet")
    text = (df.title + ". " + df.description.map(clean_text)).tolist()
    probs = predict_domains(text)
    df["domain"] = [DOMAINS[i] for i in probs.argmax(1)]
    df["domain_probs"] = [p.astype(float).round(4).tolist() for p in probs]
    df.to_parquet(DATA / "catalog.parquet", index=False, compression="zstd")
    np.save(DATA / "embeddings.npy", encode(text, "passage", 256).astype(np.float16))
    print(f"{len(df)} stages indexés avec le modèle « {selected()} »")
    print(df.domain.value_counts().to_dict())


if __name__ == "__main__":
    main()

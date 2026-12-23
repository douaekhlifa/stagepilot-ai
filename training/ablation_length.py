"""Mesure le TF-IDF sur le texte complet, puis limité aux 200 jetons lus par les réseaux. N'enregistre aucun modèle.

Usage : python -m training.ablation_length      (résultats dans evaluation/reports/ablation_longueur.json)
"""
from __future__ import annotations

import json

from preprocessing.text import tokenize
from recommendation.domains import DOMAINS
from training.train_domain import REPORTS, VOCAB, load
from training.trainer import metrics

SPLITS = ("val", "test", "internships")
KEYS = ("accuracy", "precision", "recall", "f1")


def tfidf(sets, limit: int | None) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    vec = TfidfVectorizer(tokenizer=lambda t: tokenize(t)[:limit], token_pattern=None, lowercase=False,
                          max_features=VOCAB, sublinear_tf=True, min_df=2)
    clf = LogisticRegression(alpha=0.25, max_iter=400, class_weight="balanced")
    clf.fit(vec.fit_transform(sets["train"].text), sets["train"].y)
    return {s: metrics(sets[s].y.to_numpy(), clf.predict(vec.transform(sets[s].text)), DOMAINS) for s in SPLITS}


def main() -> None:
    sets, rows = load(), []
    for limit in (200, None):
        res = tfidf(sets, limit)
        rows.append({"model": "tfidf", "tokens": limit, "results": {s: {k: r[k] for k in KEYS} for s, r in res.items()}})
        print("tfidf", limit, {s: round(r["f1"], 4) for s, r in res.items()}, flush=True)
    (REPORTS / "ablation_longueur.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

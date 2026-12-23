"""Télécharge le dataset Hugging Face puis construit le corpus d'entraînement et le catalogue de stages.

Usage : python -m data.build_dataset
"""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from preprocessing.labeling import is_internship, label_title, mask_title
from preprocessing.skills import count_skills
from preprocessing.text import clean_text, normalize

ROOT = Path(__file__).resolve().parent
RAW, OUT = ROOT / "raw", ROOT / "processed"
SOURCE = "datastax/linkedin_job_listings"
URL = f"https://huggingface.co/datasets/{SOURCE}/resolve/refs%2Fconvert%2Fparquet/default/train/{{:04d}}.parquet"
SEED, MAX_PER_CLASS, MAX_CHARS = 42, 2500, 3000
COLUMNS = ["job_id", "title", "company_name", "description", "location", "formatted_work_type",
           "formatted_experience_level", "remote_allowed", "listed_time", "job_posting_url"]
FRENCH = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "huit": 8, "dix": 10, "douze": 12}
WORDS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)} | FRENCH


def download() -> list[Path]:
    RAW.mkdir(exist_ok=True)
    paths = [RAW / f"postings_{i}.parquet" for i in range(2)]
    for i, p in enumerate(paths):
        if not p.exists():
            print(f"Téléchargement {i + 1}/2…")
            tmp = p.with_suffix(".tmp")
            urllib.request.urlretrieve(URL.format(i), tmp)
            tmp.replace(p)
    return paths


def duration(text: str) -> tuple[str | None, float | None]:
    """Durée citée dans l'annonce, sinon (None, None). Aucune valeur n'est inventée."""
    norm = normalize(text)
    number = r"(\d{1,2}|" + "|".join(WORDS) + r")"
    m = re.search(number + r"(?:\s?(?:-|–|to|a)\s?" + number + r")?[\s-]?(week|month|semaine|mois)s?\b"
                  r"(?=.{0,40}\b(?:intern|program|co-?op|assignment|summer|position|duration|commitment|long|stage))", norm)
    if not m:
        m = re.search(r"(?:duration|length|lasts?|intern(?:ship)?|duree|stage)\W.{0,25}?" + number + r"(?:\s?(?:-|–|to|a)\s?" + number +
                      r")?[\s-]?(week|month|semaine|mois)s?\b", norm)
    if not m:
        return None, None
    lo, hi = [WORDS.get(v) or int(v) if v else None for v in m.groups()[:2]]
    unit = "semaines" if m.group(3) in ("week", "semaine") else "mois"
    top = hi or lo
    if not lo or (hi and hi <= lo) or top > (52 if unit == "semaines" else 12) or (unit == "semaines" and top < 3):
        return None, None
    return (f"{lo} à {hi} {unit}" if hi else f"{lo} {unit}"), round(top / 4.33 if unit == "semaines" else top, 1)


def min_years(text: str) -> int | None:
    """Niveau d'études minimal cité, en années après le bac."""
    norm = normalize(text)
    rules = [(0, r"high school (student|diploma|senior)|\bbac requis"),
             (1, r"bachelor|undergraduate|college student|currently enrolled|associate'?s degree|4-year|accredited|bac ?\+ ?[123]|licence|\bdut\b|\bbts\b"),
             (4, r"master'?s|graduate student|\bmba\b|law student|bac ?\+ ?[45]|ingenieur|\bj\.?d\.? "), (5, r"ph\.?d|doctora")]
    return next((y for y, p in rules if re.search(p, norm)), None)


def tidy(text: str) -> str:
    """Nettoie l'annonce affichée en conservant les paragraphes."""
    lines = [clean_text(l) for l in str(text).splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def internships(df: pd.DataFrame) -> pd.DataFrame:
    types = {"Internship": "Stage", "Full-time": "Temps plein", "Part-time": "Temps partiel"}
    rows = []
    for r in df.itertuples():
        text = tidy(r.description)
        label, months = duration(text)
        rows.append({
            "id": f"li-{r.job_id}", "title": r.title.strip(), "company": r.company_name if isinstance(r.company_name, str)
            else "Entreprise non communiquée", "location": r.location, "description": text,
            "schedule": types.get(r.formatted_work_type, "Autre"),
            "remote": bool(r.remote_allowed == 1), "published": pd.to_datetime(r.listed_time, unit="ms").date().isoformat(),
            "duration": label, "duration_months": months, "min_years": min_years(text),
            "skill_counts": json.dumps(count_skills(f"{r.title}\n{text}"), ensure_ascii=False),
            "url": r.job_posting_url, "rule_domain": label_title(r.title),
        })
    return pd.DataFrame(rows).sort_values("id").reset_index(drop=True)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    df = pd.concat([pd.read_parquet(p, columns=COLUMNS) for p in download()], ignore_index=True)
    stats = {"source": SOURCE, "raw_rows": len(df)}
    df["clean"] = df.description.map(clean_text)
    df = df[df.clean.str.len() >= 200]
    stats["after_length_filter"] = len(df)
    df = df.sort_values("job_id").drop_duplicates("clean")
    stats["after_deduplication"] = len(df)

    intern = pd.Series([is_internship(t, w, d) for t, w, d in zip(df.title, df.formatted_work_type, df.clean)], df.index)
    catalog = internships(df[intern])
    stats["internships"] = len(catalog)
    stats["internships_with_duration"] = int(catalog.duration.notna().sum())
    catalog.to_parquet(OUT / "internships.parquet", index=False)

    # Les stages sont exclus de l'entraînement : ils forment un second jeu de test, plus difficile
    pool = df[~intern].copy()
    pool["label"] = pool.title.map(label_title)
    pool = pool.dropna(subset=["label"])
    stats["weakly_labeled"] = len(pool)
    pool = pool.sample(frac=1, random_state=SEED).groupby("label").head(MAX_PER_CLASS)
    pool["text"] = [mask_title(c, t)[:MAX_CHARS] for c, t in zip(pool.clean, pool.title)]
    pool["group"] = pool.company_name.fillna("inconnu-" + pool.job_id.astype(str))

    # Découpage par entreprise : une même entreprise n'est jamais dans deux jeux à la fois
    rest, test = next(GroupShuffleSplit(1, test_size=0.15, random_state=SEED).split(pool, groups=pool.group))
    pool["split"] = "train"
    pool.iloc[test, pool.columns.get_loc("split")] = "test"
    sub = pool.iloc[rest]
    _, val = next(GroupShuffleSplit(1, test_size=0.15, random_state=SEED).split(sub, groups=sub.group))
    pool.loc[sub.index[val], "split"] = "val"
    out = pool[["job_id", "title", "group", "text", "label", "split"]].sort_values("job_id")
    out.to_parquet(OUT / "domain_corpus.parquet", index=False, compression="zstd")

    stats["corpus"] = len(out)
    stats["splits"] = out.split.value_counts().to_dict()
    stats["classes"] = {k: g.split.value_counts().to_dict() for k, g in out.groupby("label")}
    stats["internship_rule_labels"] = catalog.rule_domain.value_counts().to_dict()
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

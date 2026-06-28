from pathlib import Path
import re

import pandas as pd

from db import get_connection, init_db


DATA_DIR = Path("data")
DATASET_PATH = DATA_DIR / "news_training_dataset.csv"
MAX_SAMPLES_PER_CATEGORY = 500


LABELS = ["afet", "spor", "ekonomi", "siyaset", "teknoloji", "sağlık", "eğitim"]


KEYWORDS = {
    "afet": [
        "deprem", "yangın", "sel", "kaza", "patlama", "afet", "yaralı",
        "can kaybı", "fırtına", "heyelan", "çığ",
    ],
    "spor": [
        "spor", "maç", "gol", "lig", "futbol", "basketbol", "voleybol",
        "galatasaray", "fenerbahçe", "beşiktaş", "trabzonspor", "şampiyon",
    ],
    "ekonomi": [
        "ekonomi", "borsa", "dolar", "euro", "altın", "faiz", "enflasyon",
        "piyasa", "merkez bankası", "ihracat", "ithalat", "zam", "petrol",
    ],
    "siyaset": [
        "siyaset", "bakan", "cumhurbaşkanı", "meclis", "parti", "seçim",
        "kanun", "yasa", "diplomasi", "lider",
    ],
    "teknoloji": [
        "teknoloji", "yapay zeka", "robot", "telefon", "uygulama", "yazılım",
        "siber", "bilim", "uzay", "veri", "çip",
    ],
    "sağlık": [
        "sağlık", "hastane", "doktor", "tedavi", "aşı", "ilaç", "salgın",
        "hasta", "ameliyat", "virüs",
    ],
    "eğitim": [
        "eğitim", "okul", "üniversite", "sınav", "öğrenci", "öğretmen",
        "ders", "lise", "akademi",
    ],
}


def normalize_label(label):
    label = (label or "").strip().lower()
    replacements = {
        "saglik": "sağlık",
        "sağlik": "sağlık",
        "saðlýk": "sağlık",
        "egitim": "eğitim",
        "eðitim": "eğitim",
    }
    return replacements.get(label, label)


def infer_label(row):
    text = f"{row.get('title', '')} {row.get('content', '')} {row.get('source', '')} {row.get('url', '')}".lower()
    scores = {label: 0 for label in LABELS}

    for label, words in KEYWORDS.items():
        for word in words:
            if " " in word:
                scores[label] += 2 if word in text else 0
            elif re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text):
                scores[label] += 1

    source = str(row.get("source", "")).lower()
    url = str(row.get("url", "")).lower()

    source_hints = {
        "spor": ["spor"],
        "ekonomi": ["ekonomi"],
        "teknoloji": ["teknoloji", "bilim-teknoloji"],
        "sağlık": ["saglik", "sağlık"],
        "siyaset": ["siyaset"],
    }

    for label, hints in source_hints.items():
        if any(hint in source or hint in url for hint in hints):
            scores[label] += 4

    best_label = max(scores, key=scores.get)
    if scores[best_label] > 0:
        return best_label

    current = normalize_label(row.get("category"))
    return current if current in LABELS else "siyaset"


def export_dataset():
    init_db()
    conn = get_connection()

    query = """
        SELECT title, content, category, source, url
        FROM news
        WHERE title IS NOT NULL
          AND category IS NOT NULL
          AND LTRIM(RTRIM(title)) <> ''
    """
    df = pd.read_sql(query, conn)
    conn.close()

    df["category"] = df.apply(infer_label, axis=1)
    df = df[df["category"].isin(LABELS)].copy()
    df["content"] = df["content"].fillna("")
    df["text"] = (df["title"].fillna("") + " " + df["content"]).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.len() > 20]
    df = df[["text", "category"]].drop_duplicates()
    df = (
        df.groupby("category", group_keys=False)
        .apply(lambda group: group.sample(min(len(group), MAX_SAMPLES_PER_CATEGORY), random_state=42))
        .reset_index(drop=True)
    )

    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(DATASET_PATH, index=False, encoding="utf-8-sig")

    print(f"Veri seti hazır: {DATASET_PATH}")
    print(f"Toplam örnek: {len(df)}")
    print("Kategori dağılımı:")
    print(df["category"].value_counts().to_string())


if __name__ == "__main__":
    export_dataset()

from pathlib import Path
import re

import pandas as pd

from db import get_connection, init_db


DATA_DIR = Path("data")
DATASET_PATH = DATA_DIR / "news_sentiment_dataset.csv"
MAX_SAMPLES_PER_LABEL = 500


POSITIVE_PATTERNS = [
    "başarı", "başarılı", "kazandı", "galip", "rekor", "artış", "yükseldi",
    "büyüme", "destek", "yardım", "teslim edildi", "iyileşti", "anlaşma",
    "ödül", "onaylandı", "açıldı", "hizmete girdi", "umut", "kutlama",
]

NEGATIVE_PATTERNS = [
    "can kaybı", "hayatını kaybetti", "öldü", "ölü", "yaralı", "yaralandı",
    "yıkıldı", "hasar", "enkaz", "yangın", "patlama", "sel", "kaza",
    "saldırı", "kriz", "tehlike", "tutuklandı", "çöktü", "düştü",
    "iptal", "uyarı", "felaket", "şiddet", "risk",
]

RECOVERY_PATTERNS = [
    "teslim edildi", "yardım", "destek", "iyileşti", "yeniden açıldı",
    "tamamlandı", "onarım", "konteyner", "konut", "hibe",
]


def contains_word(text, pattern):
    if " " in pattern:
        return pattern in text
    return re.search(rf"(?<!\w){re.escape(pattern)}(?!\w)", text) is not None


def infer_sentiment(row):
    text = f"{row.get('title', '')} {row.get('content', '')}".lower()

    positive = sum(2 if " " in word else 1 for word in POSITIVE_PATTERNS if contains_word(text, word))
    negative = sum(2 if " " in word else 1 for word in NEGATIVE_PATTERNS if contains_word(text, word))
    recovery = sum(1 for word in RECOVERY_PATTERNS if contains_word(text, word))

    # Afet kelimesi geçen ama yardım/teslim/onarım bağlamı olan haberleri direkt negatif yapma.
    if recovery and negative <= recovery:
        positive += recovery

    if negative >= positive + 1:
        return "negative"
    if positive >= negative + 1:
        return "positive"
    return "neutral"


def export_sentiment_dataset():
    init_db()
    conn = get_connection()

    query = """
        SELECT title, content
        FROM news
        WHERE title IS NOT NULL
          AND LTRIM(RTRIM(title)) <> ''
    """
    df = pd.read_sql(query, conn)
    conn.close()

    df["content"] = df["content"].fillna("")
    df["text"] = (df["title"].fillna("") + " " + df["content"]).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.len() > 20].copy()
    df["sentiment"] = df.apply(infer_sentiment, axis=1)
    df = df[["text", "sentiment"]].drop_duplicates()

    df = (
        df.groupby("sentiment", group_keys=False)
        .apply(lambda group: group.sample(min(len(group), MAX_SAMPLES_PER_LABEL), random_state=42))
        .reset_index(drop=True)
    )

    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(DATASET_PATH, index=False, encoding="utf-8-sig")

    print(f"Duygu veri seti hazır: {DATASET_PATH}")
    print(f"Toplam örnek: {len(df)}")
    print("Duygu dağılımı:")
    print(df["sentiment"].value_counts().to_string())


if __name__ == "__main__":
    export_sentiment_dataset()

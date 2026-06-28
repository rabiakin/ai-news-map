from db import get_connection, init_db


positive_words = [
    "kazandı", "başarı", "artış", "iyi", "mutlu", "rekor", "yükseldi",
    "anlaşma", "destek", "ödül", "gelişme", "büyüme",
]

negative_words = [
    "deprem", "ölü", "yaralı", "yangın", "kriz", "felaket", "kaza",
    "düştü", "saldırı", "uyarı", "tehlike", "sel", "patlama",
]


def analyze_sentiment(text):
    text = (text or "").lower()
    positive = sum(1 for word in positive_words if word in text)
    negative = sum(1 for word in negative_words if word in text)

    if positive > negative:
        return "positive"
    if negative > positive:
        return "negative"
    return "neutral"


def update_news_sentiments():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM news")

    for row in cursor.fetchall():
        sentiment = analyze_sentiment(f"{row.title} {row.content}")
        cursor.execute("UPDATE news SET sentiment=? WHERE id=?", (sentiment, row.id))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    update_news_sentiments()
    print("Duygu analizi tamamlandı")

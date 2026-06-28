from datetime import datetime

import feedparser

from ai_model import calculate_importance, explain_ai_decision, extract_keywords, predict_category_with_details, summarize_news
from city_coordinates import find_city
from db import archive_old_news, get_connection, init_db
from sentiment_analysis import analyze_sentiment


rss_urls = [
    "https://www.ntv.com.tr/son-dakika.rss",
    "https://www.ntv.com.tr/ekonomi.rss",
    "https://www.ntv.com.tr/spor.rss",
    "https://www.ntv.com.tr/turkiye.rss",
    "https://www.trthaber.com/sondakika_articles.rss",
    "https://www.trthaber.com/ekonomi_articles.rss",
    "https://www.trthaber.com/spor_articles.rss",
    "https://www.haberturk.com/rss",
    "https://www.haberturk.com/rss/ekonomi.xml",
    "https://www.haberturk.com/rss/spor.xml",
    "https://www.haberturk.com/rss/kategori/siyaset.xml",
    "https://www.haberturk.com/rss/kategori/saglik.xml",
    "https://www.haberturk.com/rss/kategori/teknoloji.xml",
    "https://rss.haberler.com/",
    "https://www.aa.com.tr/tr/teyithatti/rss/news?cat=0",
    "https://www.aa.com.tr/tr/teyithatti/rss/news?cat=ekonomi",
    "https://www.aa.com.tr/tr/teyithatti/rss/news?cat=bilim-teknoloji",
]


def parse_date(entry):
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        return datetime(*entry.published_parsed[:6])
    return datetime.now()


def fetch_news(max_entries_per_feed=None):
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    added = 0

    for rss_url in rss_urls:
        feed = feedparser.parse(rss_url)
        source = feed.feed.get("title", "RSS")

        entries = feed.entries[:max_entries_per_feed] if max_entries_per_feed else feed.entries

        for entry in entries:
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()
            content = entry.get("summary", "")

            if not title or not link:
                continue

            cursor.execute("SELECT id FROM news WHERE title=? OR url=?", (title, link))
            if cursor.fetchone():
                continue

            text = f"{title} {content}"
            category_prediction = predict_category_with_details(text)
            category = category_prediction["label"]
            sentiment = analyze_sentiment(text)
            city, (lat, lon) = find_city(text)
            importance = calculate_importance(text, category)
            published_at = parse_date(entry)
            keywords = extract_keywords(text)
            ai_summary = summarize_news(title, content)
            ai_explanation = explain_ai_decision(category, sentiment, city, keywords)

            cursor.execute(
                """
                INSERT INTO news(
                    title, content, category, sentiment, lat, lon, url,
                    city, source, published_at, importance_score,
                    ai_summary, ai_keywords, ai_explanation, ai_model, ai_confidence
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title, content, category, sentiment, lat, lon, link,
                    city, source, published_at, importance,
                    ai_summary, ",".join(keywords), ai_explanation,
                    category_prediction["model"], category_prediction["confidence"],
                ),
            )
            added += 1

    conn.commit()
    conn.close()
    archive_old_news()
    return added


if __name__ == "__main__":
    added_count = fetch_news()
    print(f"Haberler güncellendi. Yeni haber sayısı: {added_count}")

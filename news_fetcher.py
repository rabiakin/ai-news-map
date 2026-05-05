import feedparser
import sqlite3

# 🔥 FARKLI KATEGORİLERDEN RSS
rss_urls = [
    "https://www.ntv.com.tr/son-dakika.rss",
    "https://www.ntv.com.tr/ekonomi.rss",
    "https://www.ntv.com.tr/spor.rss",
    "https://www.ntv.com.tr/turkiye.rss"
]

conn = sqlite3.connect("news.db")
cursor = conn.cursor()

for url in rss_urls:

    feed = feedparser.parse(url)

    for entry in feed.entries:

        title = entry.title
        link = entry.link
        content = entry.summary if "summary" in entry else ""

        # aynı haber varsa ekleme
        cursor.execute("SELECT * FROM news WHERE title=?", (title,))
        exists = cursor.fetchone()

        if not exists:

            cursor.execute(
                "INSERT INTO news(title, content, category, sentiment, lat, lon, url) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (title, content, "unknown", "neutral", 0, 0, link)
            )

conn.commit()
conn.close()

print("Haberler güncellendi")
from flask import Flask, jsonify, render_template, request
import json
from pathlib import Path
from threading import Lock, Thread

from ai_model import extract_keywords, summarize_news
from db import get_connection, init_db
from news_fetcher import fetch_news
from trained_ai_model import get_model_status


app = Flask(__name__)
METRICS_PATH = Path("trained_model/model_metrics.json")
refresh_lock = Lock()
refresh_status = {
    "running": False,
    "added": 0,
    "message": "Haber akışı hazır",
    "error": "",
}


def split_values(value):
    if not value:
        return []
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def normalize_city(value):
    replacements = {
        "Istanbul": "İstanbul",
        "Izmir": "İzmir",
        "Eskisehir": "Eskişehir",
        "Diyarbakir": "Diyarbakır",
        "Mugla": "Muğla",
        "Aydin": "Aydın",
        "Agri": "Ağrı",
        "Balikesir": "Balıkesir",
    }
    return replacements.get(value, value)


def normalize_label(value):
    value = (value or "").strip().lower()
    replacements = {
        "e\u00f0itim": "eğitim",
        "egitim": "eğitim",
        "sa\u00f0l\u00fdk": "sağlık",
        "saglik": "sağlık",
        "sağlik": "sağlık",
        "teknolojı": "teknoloji",
    }
    return replacements.get(value, value)


def row_to_news(row):
    title = row.title or ""
    content = row.content or ""
    category = normalize_label(row.category or "genel")
    sentiment = normalize_label(row.sentiment or "neutral")
    city = row.city or ""
    importance = row.importance_score or 1
    ai_summary = row.ai_summary or summarize_news(title, content)
    ai_keywords = row.ai_keywords or ",".join(extract_keywords(f"{title} {content}"))

    return {
        "id": row.id,
        "title": title,
        "content": content,
        "category": category,
        "sentiment": sentiment,
        "city": city,
        "lat": float(row.lat or 0),
        "lon": float(row.lon or 0),
        "url": row.url or "#",
        "source": row.source or "RSS",
        "published_at": row.published_at.isoformat() if row.published_at else "",
        "importance_score": int(importance),
        "ai_summary": ai_summary,
        "ai_keywords": ai_keywords,
        "ai_explanation": row.ai_explanation or "",
        "ai_model": row.ai_model or "TF-IDF + Naive Bayes",
        "ai_confidence": round(float(row.ai_confidence or 0), 4),
    }


def score_news(news, profile):
    if not profile:
        return news["importance_score"]

    score = news["importance_score"]
    interests = split_values(profile.get("interests"))
    keywords = split_values(profile.get("keywords"))
    profile_city = (profile.get("city") or "").lower()
    text = f"{news['title']} {news['content']} {news['city']}".lower()

    if profile_city and profile_city in (news["city"] or "").lower():
        score += 4
    if news["category"] in interests:
        score += 5
    score += sum(2 for keyword in keywords if keyword in text)

    if score >= 7:
        reason = "Profilinle yüksek uyumlu"
    elif score >= 4:
        reason = "İlgi alanlarınla ilişkili"
    else:
        reason = "Genel haber"

    news["recommendation_score"] = score
    news["recommendation_reason"] = reason
    news["is_featured"] = score >= 4
    news["ai_profile_note"] = build_profile_note(news, profile, score)
    return score


def build_profile_note(news, profile, score):
    if not profile:
        return "AI bu haberi genel gündem akışına göre sıraladı."

    signals = []
    interests = split_values(profile.get("interests"))
    keywords = split_values(profile.get("keywords"))
    profile_city = (profile.get("city") or "").lower()
    text = f"{news['title']} {news['content']} {news['city']}".lower()

    if profile_city and profile_city in (news["city"] or "").lower():
        signals.append(f"şehir eşleşmesi: {profile.get('city')}")
    if news["category"] in interests:
        signals.append(f"kategori eşleşmesi: {news['category']}")
    matched_keywords = [keyword for keyword in keywords if keyword in text]
    if matched_keywords:
        signals.append("anahtar kelime: " + ", ".join(matched_keywords[:3]))

    if not signals:
        signals.append("güncellik ve haber önemi")

    return f"AI öneri skoru {score}. " + "; ".join(signals) + "."


def fetch_profile(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, city, interests, keywords FROM users WHERE id=?", user_id)
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "id": row.id,
        "name": row.name,
        "city": row.city or "",
        "interests": row.interests or "",
        "keywords": row.keywords or "",
    }


def get_model_metrics():
    if not METRICS_PATH.exists():
        return {}

    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


@app.before_request
def prepare_database():
    init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/haberler")
def haberler():
    return render_template("news.html")


@app.route("/analiz")
def analiz():
    return render_template("analysis.html")


@app.route("/api/users", methods=["GET", "POST"])
def users():
    if request.method == "POST":
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        city = normalize_city((data.get("city") or "").strip())
        interests = ",".join(split_values(data.get("interests")))
        keywords = ",".join(split_values(data.get("keywords")))

        if not name:
            return jsonify({"error": "İsim zorunludur"}), 400

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users(name, city, interests, keywords) VALUES (?, ?, ?, ?)",
            (name, city, interests, keywords),
        )
        conn.commit()
        cursor.execute("SELECT @@IDENTITY")
        user_id = int(cursor.fetchone()[0])
        conn.close()

        return jsonify({"id": user_id, "name": name, "city": city, "interests": interests, "keywords": keywords})

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, city, interests, keywords FROM users ORDER BY id")
    rows = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": row.id,
            "name": row.name,
            "city": row.city or "",
            "interests": row.interests or "",
            "keywords": row.keywords or "",
        }
        for row in rows
    ])


@app.route("/news")
def news():
    user_id = request.args.get("user_id", type=int)
    query = (request.args.get("q") or "").strip().lower()
    category = (request.args.get("category") or "").strip().lower()
    sentiment = (request.args.get("sentiment") or "").strip().lower()
    city = normalize_city((request.args.get("city") or "").strip())

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, title, content, category, sentiment, lat, lon, url, city, source,
               published_at, importance_score, ai_summary, ai_keywords, ai_explanation,
               ai_model, ai_confidence
        FROM news
        ORDER BY COALESCE(published_at, created_at) DESC, id DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()

    profile = fetch_profile(user_id) if user_id else None
    news_list = [row_to_news(row) for row in rows]

    if query:
        news_list = [
            item for item in news_list
            if query in f"{item['title']} {item['content']} {item['city']} {item['source']}".lower()
        ]
    if category:
        news_list = [item for item in news_list if item["category"] == category]
    if sentiment:
        news_list = [item for item in news_list if item["sentiment"] == sentiment]
    if city:
        news_list = [item for item in news_list if city.lower() in (item["city"] or "").lower()]

    for item in news_list:
        score_news(item, profile)

    news_list.sort(key=lambda item: (item["published_at"], item.get("recommendation_score", 0), item["id"]), reverse=True)
    return jsonify(news_list)


@app.route("/api/analysis")
def analysis_api():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM news")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT category, COUNT(*) FROM news GROUP BY category")
    categories = {}
    for row in cursor.fetchall():
        label = normalize_label(row[0] or "genel")
        categories[label] = categories.get(label, 0) + row[1]

    cursor.execute("SELECT sentiment, COUNT(*) FROM news GROUP BY sentiment")
    sentiments = {}
    for row in cursor.fetchall():
        label = normalize_label(row[0] or "neutral")
        sentiments[label] = sentiments.get(label, 0) + row[1]

    cursor.execute(
        """
        SELECT TOP 8 COALESCE(city, 'Belirsiz') AS city_name, COUNT(*) AS total
        FROM news
        GROUP BY COALESCE(city, 'Belirsiz')
        ORDER BY total DESC
        """
    )
    cities = [{"city": row.city_name, "total": row.total} for row in cursor.fetchall()]

    cursor.execute(
        """
        SELECT TOP 7 CONVERT(date, COALESCE(published_at, created_at)) AS news_day, COUNT(*) AS total
        FROM news
        GROUP BY CONVERT(date, COALESCE(published_at, created_at))
        ORDER BY news_day DESC
        """
    )
    timeline_rows = cursor.fetchall()
    timeline = [
        {"date": row.news_day.isoformat() if hasattr(row.news_day, "isoformat") else str(row.news_day or "Belirsiz"), "total": row.total}
        for row in reversed(timeline_rows)
    ]

    conn.close()

    return jsonify({
        "total": total,
        "categories": categories,
        "sentiments": sentiments,
        "cities": cities,
        "timeline": timeline,
        "model": get_model_status(),
        "model_metrics": get_model_metrics(),
    })


@app.route("/api/model-status")
def model_status_api():
    return jsonify(get_model_status())


@app.route("/api/model-metrics")
def model_metrics_api():
    return jsonify(get_model_metrics())


@app.route("/api/refresh-news", methods=["POST"])
def refresh_news_api():
    with refresh_lock:
        if refresh_status["running"]:
            return jsonify(refresh_status), 202

        refresh_status.update({
            "running": True,
            "added": 0,
            "message": "Haber kaynakları arka planda güncelleniyor",
            "error": "",
        })

    Thread(target=run_refresh_job, daemon=True).start()
    return jsonify(refresh_status), 202


@app.route("/api/refresh-status")
def refresh_status_api():
    with refresh_lock:
        return jsonify(dict(refresh_status))


def run_refresh_job():
    try:
        added_count = fetch_news(max_entries_per_feed=3)
        message = f"{added_count} yeni haber eklendi" if added_count else "Haber akışı zaten güncel"
        with refresh_lock:
            refresh_status.update({
                "running": False,
                "added": added_count,
                "message": message,
                "error": "",
            })
    except Exception as exc:
        with refresh_lock:
            refresh_status.update({
                "running": False,
                "added": 0,
                "message": "Güncelleme tamamlanamadı",
                "error": str(exc),
            })


if __name__ == "__main__":
    app.run(debug=True)

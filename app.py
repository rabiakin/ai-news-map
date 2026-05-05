from flask import Flask, render_template, jsonify
import pyodbc

app = Flask(__name__)


# Ana sayfa (harita)
@app.route("/")
def index():
    return render_template("index.html")


# API - Veritabanından haberleri çek
@app.route("/news")
def news():

    conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)
    cursor = conn.cursor()

    cursor.execute("SELECT title, category, sentiment, lat, lon, url FROM news")
    rows = cursor.fetchall()

    news_list = []

    for row in rows:
        news_list.append({
            "title": row[0],
            "category": row[1],
            "sentiment": row[2],
            "lat": row[3],
            "lon": row[4],
            "url": row[5]
        })

    conn.close()

    return jsonify(news_list)


# Dashboard sayfası
@app.route("/dashboard")
def dashboard():

    conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM news")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM news WHERE category='afet'")
    disaster = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM news WHERE category='spor'")
    sport = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM news WHERE category='ekonomi'")
    economy = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        disaster=disaster,
        sport=sport,
        economy=economy
    )


# Haberler sayfası
@app.route("/haberler")
def haberler():
    return render_template("news.html")


# Analiz sayfası
@app.route("/analiz")
def analiz():
    return render_template("analysis.html")


# Server başlat
if __name__ == "__main__":
    app.run(debug=True)
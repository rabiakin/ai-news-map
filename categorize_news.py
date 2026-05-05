import sqlite3

conn = sqlite3.connect("news.db")
cursor = conn.cursor()

cursor.execute("SELECT id, title FROM news")
rows = cursor.fetchall()

for row in rows:

    news_id = row[0]
    title = row[1].lower()

    category = "genel"

    # AFET
    if any(word in title for word in [
        "deprem","yangın","sel","kaza","patlama","felaket","ölü","yaralı"
    ]):
        category = "afet"

    # SPOR
    elif any(word in title for word in [
        "maç","gol","lig","şampiyon","galatasaray","fenerbahçe","beşiktaş","trabzon"
    ]):
        category = "spor"

    # EKONOMİ
    elif any(word in title for word in [
        "dolar","borsa","ekonomi","faiz","enflasyon","altın","piyasa"
    ]):
        category = "ekonomi"

    cursor.execute(
        "UPDATE news SET category=? WHERE id=?",
        (category, news_id)
    )

conn.commit()
conn.close()

print("Haberler kategorize edildi")
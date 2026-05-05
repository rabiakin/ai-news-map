import pyodbc

positive_words = [
"kazandı","başarı","artış","iyi","mutlu","rekor"
]

negative_words = [
"deprem","ölü","yaralı","yangın","kriz","felaket","kaza"
]

 conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()

cursor.execute("SELECT id,title FROM news")

rows = cursor.fetchall()

for row in rows:

    news_id = row[0]
    title = row[1].lower()

    sentiment = "neutral"

    for word in positive_words:
        if word in title:
            sentiment = "positive"

    for word in negative_words:
        if word in title:
            sentiment = "negative"

    cursor.execute(
        "UPDATE news SET sentiment=? WHERE id=?",
        (sentiment,news_id)
    )

conn.commit()
conn.close()

print("Duygu analizi tamamlandı")
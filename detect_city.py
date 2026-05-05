import pyodbc
import spacy
from city_coordinates import cities

nlp = spacy.load("xx_ent_wiki_sm")

conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()

cursor.execute("SELECT id, title, content FROM news")
rows = cursor.fetchall()

for row in rows:

    news_id = row[0]
    text = row[1] + " " + row[2]

    doc = nlp(text)

    for ent in doc.ents:

        if ent.label_ == "LOC":

            city = ent.text

            if city in cities:

                lat, lon = cities[city]

                cursor.execute(
                    "UPDATE news SET lat=?, lon=? WHERE id=?",
                    (lat, lon, news_id)
                )

conn.commit()
conn.close()

print("NLP şehir tespiti tamamlandı")
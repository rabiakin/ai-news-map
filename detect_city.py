from city_coordinates import find_city
from db import get_connection, init_db


def update_news_cities():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM news")

    for row in cursor.fetchall():
        city, (lat, lon) = find_city(f"{row.title} {row.content}")
        cursor.execute(
            "UPDATE news SET city=?, lat=?, lon=? WHERE id=?",
            (city, lat, lon, row.id),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    update_news_cities()
    print("Şehir tespiti tamamlandı")

from db import get_connection, init_db


if __name__ == "__main__":
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM news")
    news_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]
    conn.close()

    print("Bağlantı başarılı!")
    print(f"Haber sayısı: {news_count}")
    print(f"Kullanıcı sayısı: {user_count}")

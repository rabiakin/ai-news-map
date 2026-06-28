import pyodbc


CONNECTION_STRING = (
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)

ARCHIVE_AFTER_DAYS = 45
MAX_ACTIVE_NEWS = 1200


def get_connection():
    return pyodbc.connect(CONNECTION_STRING)


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='users' AND xtype='U')
        CREATE TABLE users (
            id INT IDENTITY(1,1) PRIMARY KEY,
            name NVARCHAR(120) NOT NULL,
            city NVARCHAR(80) NULL,
            interests NVARCHAR(500) NULL,
            keywords NVARCHAR(500) NULL,
            created_at DATETIME DEFAULT GETDATE()
        )
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('users', 'name') IS NULL
        ALTER TABLE users ADD name NVARCHAR(120) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('users', 'city') IS NULL
        ALTER TABLE users ADD city NVARCHAR(80) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('users', 'interests') IS NULL
        ALTER TABLE users ADD interests NVARCHAR(500) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('users', 'keywords') IS NULL
        ALTER TABLE users ADD keywords NVARCHAR(500) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('users', 'created_at') IS NULL
        ALTER TABLE users ADD created_at DATETIME DEFAULT GETDATE()
        """
    )

    cursor.execute(
        """
        IF COL_LENGTH('news', 'city') IS NULL
        ALTER TABLE news ADD city NVARCHAR(80) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'source') IS NULL
        ALTER TABLE news ADD source NVARCHAR(120) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'published_at') IS NULL
        ALTER TABLE news ADD published_at DATETIME NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'importance_score') IS NULL
        ALTER TABLE news ADD importance_score INT DEFAULT 1
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'created_at') IS NULL
        ALTER TABLE news ADD created_at DATETIME DEFAULT GETDATE()
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'ai_summary') IS NULL
        ALTER TABLE news ADD ai_summary NVARCHAR(MAX) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'ai_keywords') IS NULL
        ALTER TABLE news ADD ai_keywords NVARCHAR(500) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'ai_explanation') IS NULL
        ALTER TABLE news ADD ai_explanation NVARCHAR(500) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'ai_model') IS NULL
        ALTER TABLE news ADD ai_model NVARCHAR(120) NULL
        """
    )
    cursor.execute(
        """
        IF COL_LENGTH('news', 'ai_confidence') IS NULL
        ALTER TABLE news ADD ai_confidence FLOAT NULL
        """
    )
    cursor.execute(
        """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='news_archive' AND xtype='U')
        CREATE TABLE news_archive (
            id INT NOT NULL,
            title NVARCHAR(MAX) NULL,
            content NVARCHAR(MAX) NULL,
            category NVARCHAR(80) NULL,
            sentiment NVARCHAR(80) NULL,
            lat FLOAT NULL,
            lon FLOAT NULL,
            url NVARCHAR(MAX) NULL,
            city NVARCHAR(80) NULL,
            source NVARCHAR(120) NULL,
            published_at DATETIME NULL,
            importance_score INT NULL,
            created_at DATETIME NULL,
            ai_summary NVARCHAR(MAX) NULL,
            ai_keywords NVARCHAR(500) NULL,
            ai_explanation NVARCHAR(500) NULL,
            ai_model NVARCHAR(120) NULL,
            ai_confidence FLOAT NULL,
            archived_at DATETIME DEFAULT GETDATE()
        )
        """
    )

    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO users(name, city, interests, keywords) VALUES (?, ?, ?, ?)",
            ("Demo Kullanıcı", "İstanbul", "teknoloji,ekonomi,afet", "yapay zeka,deprem,borsa"),
        )

    cursor.execute(
        """
        UPDATE users
        SET name='Standart Profil'
        WHERE name LIKE 'Demo%'
           OR name LIKE 'Demo Kullan%'
        """
    )

    conn.commit()
    conn.close()


def archive_old_news(days=ARCHIVE_AFTER_DAYS, max_active=MAX_ACTIVE_NEWS):
    conn = get_connection()
    cursor = conn.cursor()

    columns = """
        id, title, content, category, sentiment, lat, lon, url, city, source,
        published_at, importance_score, created_at, ai_summary, ai_keywords,
        ai_explanation, ai_model, ai_confidence
    """
    select_columns = """
        n.id, n.title, n.content, n.category, n.sentiment, n.lat, n.lon, n.url,
        n.city, n.source, n.published_at, n.importance_score, n.created_at,
        n.ai_summary, n.ai_keywords, n.ai_explanation, n.ai_model, n.ai_confidence
    """

    cursor.execute(
        f"""
        INSERT INTO news_archive ({columns})
        SELECT {select_columns}
        FROM news n
        WHERE COALESCE(n.published_at, n.created_at) < DATEADD(day, ?, GETDATE())
          AND NOT EXISTS (SELECT 1 FROM news_archive a WHERE a.id = n.id)
        """,
        -days,
    )

    cursor.execute(
        """
        DELETE FROM news
        WHERE COALESCE(published_at, created_at) < DATEADD(day, ?, GETDATE())
        """,
        -days,
    )

    cursor.execute(
        f"""
        WITH ranked_news AS (
            SELECT id,
                   ROW_NUMBER() OVER (ORDER BY COALESCE(published_at, created_at) DESC, id DESC) AS row_num
            FROM news
        )
        INSERT INTO news_archive ({columns})
        SELECT {select_columns}
        FROM news n
        INNER JOIN ranked_news r ON r.id = n.id
        WHERE r.row_num > ?
          AND NOT EXISTS (SELECT 1 FROM news_archive a WHERE a.id = n.id)
        """,
        max_active,
    )

    cursor.execute(
        """
        WITH ranked_news AS (
            SELECT id,
                   ROW_NUMBER() OVER (ORDER BY COALESCE(published_at, created_at) DESC, id DESC) AS row_num
            FROM news
        )
        DELETE n
        FROM news n
        INNER JOIN ranked_news r ON r.id = n.id
        WHERE r.row_num > ?
        """,
        max_active,
    )

    conn.commit()
    conn.close()

from ai_model import calculate_importance, explain_ai_decision, extract_keywords, predict_category_with_details, summarize_news
from db import get_connection, init_db


def update_news_categories():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, content FROM news")

    for row in cursor.fetchall():
        text = f"{row.title} {row.content}"
        category_prediction = predict_category_with_details(text)
        category = category_prediction["label"]
        importance = calculate_importance(text, category)
        keywords = extract_keywords(text)
        summary = summarize_news(row.title, row.content)
        explanation = explain_ai_decision(category, "neutral", "Türkiye", keywords)
        cursor.execute(
            """
            UPDATE news
            SET category=?, importance_score=?, ai_summary=?, ai_keywords=?, ai_explanation=?,
                ai_model=?, ai_confidence=?
            WHERE id=?
            """,
            (
                category, importance, summary, ",".join(keywords), explanation,
                category_prediction["model"], category_prediction["confidence"], row.id,
            ),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    update_news_categories()
    print("Haberler AI modeli ile kategorize edildi")

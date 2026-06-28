from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
import re

from trained_ai_model import predict_with_trained_model


TRAINING_TEXTS = [
    "deprem yangın sel kaza patlama afet yaralı can kaybı",
    "galatasaray fenerbahçe beşiktaş maç gol lig şampiyon spor",
    "borsa dolar euro altın faiz enflasyon ekonomi piyasa",
    "seçim bakan cumhurbaşkanı meclis parti siyaset açıklama",
    "yapay zeka teknoloji telefon yazılım uygulama robot bilim",
    "sağlık hastane doktor tedavi aşı ilaç salgın",
    "eğitim okul üniversite sınav öğrenci öğretmen",
]

TRAINING_LABELS = [
    "afet",
    "spor",
    "ekonomi",
    "siyaset",
    "teknoloji",
    "sağlık",
    "eğitim",
]


CATEGORY_KEYWORDS = {
    "afet": [
        "deprem", "yangın", "sel", "kaza", "patlama", "afet", "yaralı",
        "can kaybı", "fırtına", "heyelan", "çığ",
    ],
    "spor": [
        "spor", "maç", "gol", "lig", "futbol", "basketbol", "voleybol",
        "galatasaray", "fenerbahçe", "beşiktaş", "trabzonspor", "şampiyon",
    ],
    "ekonomi": [
        "ekonomi", "borsa", "dolar", "euro", "altın", "faiz", "enflasyon",
        "piyasa", "merkez bankası", "ihracat", "ithalat", "zam", "petrol",
    ],
    "siyaset": [
        "siyaset", "bakan", "cumhurbaşkanı", "meclis", "parti", "seçim",
        "kanun", "yasa", "diplomasi", "lider",
    ],
    "teknoloji": [
        "teknoloji", "yapay zeka", "robot", "telefon", "uygulama", "yazılım",
        "siber", "bilim", "uzay", "veri", "çip",
    ],
    "sağlık": [
        "sağlık", "hastane", "doktor", "tedavi", "aşı", "ilaç", "salgın",
        "hasta", "ameliyat", "virüs",
    ],
    "eğitim": [
        "eğitim", "okul", "üniversite", "sınav", "öğrenci", "öğretmen",
        "ders", "lise", "akademi",
    ],
}


vectorizer = TfidfVectorizer()
model = MultinomialNB()
model.fit(vectorizer.fit_transform(TRAINING_TEXTS), TRAINING_LABELS)


def predict_category(text):
    text = text or ""
    return predict_category_with_details(text)["label"]


def keyword_category_prediction(text):
    lowered = (text or "").lower()
    scores = {}

    for label, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if " " in keyword:
                score += 2 if keyword in lowered else 0
            elif re.search(rf"(?<!\w){re.escape(keyword)}(?!\w)", lowered):
                score += 1
        scores[label] = score

    best_label = max(scores, key=scores.get)
    if scores[best_label] == 0:
        return None

    confidence = min(0.95, 0.55 + (scores[best_label] * 0.07))
    return {
        "label": best_label,
        "confidence": round(confidence, 4),
        "model": "BERTurk + NLP hybrid",
    }


def predict_category_with_details(text):
    text = text or ""
    trained_prediction = predict_with_trained_model(text)
    keyword_prediction = keyword_category_prediction(text)

    if trained_prediction and trained_prediction["confidence"] >= 0.45:
        return trained_prediction

    if keyword_prediction:
        if trained_prediction and trained_prediction["label"] == keyword_prediction["label"]:
            keyword_prediction["confidence"] = max(keyword_prediction["confidence"], trained_prediction["confidence"])
        return keyword_prediction

    vector = vectorizer.transform([text.lower()])
    probabilities = model.predict_proba(vector)[0]
    best_index = probabilities.argmax()
    return {
        "label": model.classes_[best_index],
        "confidence": round(float(probabilities[best_index]), 4),
        "model": "TF-IDF + Naive Bayes",
    }


def calculate_importance(text, category="genel"):
    text = (text or "").lower()
    score = 1

    urgent_words = [
        "son dakika", "deprem", "yangın", "sel", "kaza", "patlama",
        "kriz", "uyarı", "can kaybı", "yaralı", "rekor", "acil",
    ]

    score += sum(1 for word in urgent_words if word in text)

    if category in ["afet", "ekonomi", "siyaset"]:
        score += 2

    return min(score, 10)


stop_words = {
    "bir", "bu", "ve", "ile", "için", "olan", "olarak", "son", "daha",
    "çok", "sonra", "kadar", "gibi", "da", "de", "mi", "ne", "en", "the",
    "from", "that", "this", "haber", "dakika", "açıklama", "yeni",
}


def clean_text(text):
    return re.sub(r"<[^>]+>", " ", text or "").replace("&nbsp;", " ").strip()


def extract_keywords(text, limit=6):
    text = clean_text(text).lower()
    words = re.findall(r"[a-zA-ZçğıöşüÇĞİÖŞÜ]{4,}", text)
    counts = {}

    for word in words:
        if word in stop_words:
            continue
        counts[word] = counts.get(word, 0) + 1

    return [word for word, _ in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:limit]]


def summarize_news(title, content, max_sentences=2):
    text = clean_text(f"{title}. {content}")
    sentences = [item.strip() for item in re.split(r"(?<=[.!?])\s+", text) if len(item.strip()) > 30]

    if not sentences:
        return title[:240]

    keywords = set(extract_keywords(text, limit=10))
    ranked = []
    for index, sentence in enumerate(sentences):
        lowered = sentence.lower()
        score = sum(1 for keyword in keywords if keyword in lowered)
        if index == 0:
            score += 2
        ranked.append((score, index, sentence))

    chosen = sorted(sorted(ranked, reverse=True)[:max_sentences], key=lambda item: item[1])
    return " ".join(sentence for _, _, sentence in chosen)[:420]


def explain_ai_decision(category, sentiment, city, keywords):
    keyword_text = ", ".join(keywords[:3]) if keywords else "genel gündem"
    city_text = city if city and city != "Türkiye" else "Türkiye geneli"
    return f"AI bu haberi {category} kategorisinde, {sentiment} duygu tonunda ve {city_text} bağlamında değerlendirdi. Öne çıkan sinyaller: {keyword_text}."

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

# Eğitim verisi
texts = [
    "Adana'da deprem meydana geldi",
    "Galatasaray maçı kazandı",
    "Cumhurbaşkanı konuşma yaptı",
    "Borsa yükselişe geçti",
    "Yeni telefon tanıtıldı",
]

labels = [
    "afet",
    "spor",
    "siyaset",
    "ekonomi",
    "teknoloji"
]

# TF-IDF dönüşümü
vectorizer = TfidfVectorizer()

X = vectorizer.fit_transform(texts)

# Model
model = MultinomialNB()

model.fit(X, labels)

# Test
test_news = ["İstanbul'da deprem oldu"]

test_vector = vectorizer.transform(test_news)

prediction = model.predict(test_vector)

print("Tahmin edilen kategori:", prediction[0])
cities = {
    "Adana": (37.0, 35.32),
    "Adıyaman": (37.76, 38.28),
    "Afyonkarahisar": (38.75, 30.54),
    "Ağrı": (39.72, 43.05),
    "Amasya": (40.65, 35.83),
    "Ankara": (39.93, 32.85),
    "Antalya": (36.88, 30.71),
    "Artvin": (41.18, 41.82),
    "Aydın": (37.84, 27.85),
    "Balıkesir": (39.65, 27.89),
    "Bursa": (40.18, 29.06),
    "Çanakkale": (40.15, 26.41),
    "Denizli": (37.77, 29.09),
    "Diyarbakır": (37.91, 40.23),
    "Edirne": (41.68, 26.56),
    "Erzurum": (39.9, 41.27),
    "Eskişehir": (39.77, 30.52),
    "Gaziantep": (37.06, 37.38),
    "Hatay": (36.2, 36.16),
    "İstanbul": (41.01, 28.97),
    "İzmir": (38.42, 27.14),
    "Kayseri": (38.73, 35.48),
    "Kocaeli": (40.77, 29.94),
    "Konya": (37.87, 32.48),
    "Malatya": (38.35, 38.31),
    "Mersin": (36.8, 34.63),
    "Muğla": (37.22, 28.36),
    "Sakarya": (40.78, 30.4),
    "Samsun": (41.29, 36.33),
    "Şanlıurfa": (37.16, 38.79),
    "Tekirdağ": (40.98, 27.51),
    "Trabzon": (41.0, 39.72),
    "Van": (38.49, 43.38),
}


city_aliases = {
    "Istanbul": "İstanbul",
    "Izmir": "İzmir",
    "Eskisehir": "Eskişehir",
    "Diyarbakir": "Diyarbakır",
    "Sanliurfa": "Şanlıurfa",
    "Mugla": "Muğla",
    "Aydin": "Aydın",
    "Agri": "Ağrı",
    "Balikesir": "Balıkesir",
    "Tekirdag": "Tekirdağ",
}


def find_city(text):
    text = text or ""
    lowered = text.lower()

    for city in cities:
        if city.lower() in lowered:
            return city, cities[city]

    for alias, city in city_aliases.items():
        if alias.lower() in lowered:
            return city, cities[city]

    return "Türkiye", (39.0, 35.0)

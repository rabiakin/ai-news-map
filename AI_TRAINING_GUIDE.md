# AI News Intelligence - Yapay Zeka Eğitim Rehberi

Bu projede haberler metin verisi olduğu için Roboflow yerine NLP odaklı bir model kullanıldı.
Roboflow görüntü/video modelleri için uygundur; bu projede ise Türkçe haber metni sınıflandırıyoruz.

## Kullanılan AI Yapısı

1. BERTurk tabanlı haber sınıflandırma modeli
   - Base model: `dbmdz/bert-base-turkish-cased`
   - Görev: haber kategorisi tahmini
   - Kategoriler: afet, spor, ekonomi, siyaset, teknoloji, sağlık, eğitim

2. NLP destekli hibrit karar katmanı
   - BERTurk güveni yüksekse BERTurk tahmini kullanılır.
   - Güven düşükse haber alanına özel anahtar kelime sinyalleriyle karar desteklenir.
   - Bu sayede demo sırasında model daha tutarlı çalışır.

3. AI haber özeti ve anahtar kelime çıkarımı
   - Haber metninden kısa özet üretilir.
   - Öne çıkan anahtar kelimeler çıkarılır.
   - Profil eşleşmesine göre öneri gerekçesi gösterilir.

## Eğitim Akışı

### 1. Haberleri veritabanından eğitim dosyasına aktar

```bash
python dataset_export.py
```

Çıktı:

```text
data/news_training_dataset.csv
```

Bu dosyada iki ana kolon vardır:

- `text`: haber başlığı + içerik
- `category`: eğitim etiketi

### 2. BERTurk modelini eğit

```bash
python train_berturk_model.py
```

Çıktılar:

```text
trained_model/
trained_model/model_metrics.json
```

`trained_model` klasörü uygulamanın kullandığı eğitilmiş modeldir.

### 3. Veritabanındaki haberleri eğitilmiş modelle güncelle

```bash
python categorize_news.py
```

Bu komut haberlerin:

- kategorisini
- AI model adını
- güven skorunu
- özetini
- anahtar kelimelerini

günceller.

## Hocaya Nasıl Anlatılır?

Projede haber metinlerini sınıflandırmak için Türkçe BERT modeli olan BERTurk fine-tune edildi.
RSS kaynaklarından toplanan haberler eğitim veri setine dönüştürüldü.
Model, haberleri afet, spor, ekonomi, siyaset, teknoloji, sağlık ve eğitim kategorilerine ayırıyor.
Arayüzde her haber için modelin tahmini, güven skoru, AI özeti ve kullanıcı profiline göre öneri gerekçesi gösteriliyor.

Ek olarak, model güveni düşük olduğunda NLP tabanlı bir hibrit karar katmanı devreye giriyor.
Bu yapı gerçek projelerde kullanılan güven eşiği ve kural destekli AI yaklaşımına benzer.

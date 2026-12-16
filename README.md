# Customer Churn Prediction System

## Proje Hakkında

Bu proje, telekomünikasyon sektöründeki müşterilerin aboneliklerini sonlandırma olasılığını tahmin etmek amacıyla geliştirilmiştir.

Sistem; PostgreSQL veritabanı, Python ile makine öğrenmesi, Flask tabanlı web arayüzü ve Docker teknolojilerini kullanmaktadır.

## Kullanılan Teknolojiler

- Python
- PostgreSQL
- Docker Desktop
- Flask
- Pandas
- Scikit-learn
- Psycopg
- Joblib
- Swagger (Flasgger)
- HTML, CSS ve JavaScript
- Logistic Regression

## Veri Seti

Projede Kaggle üzerinden alınan Telco Customer Churn veri seti kullanılmıştır.

- 7.043 müşteri
- 21 sütun

Veri seti: https://www.kaggle.com/datasets/blastchar/telco-customer-churn

## Makine Öğrenmesi Modeli

Müşteri kaybı tahmini için Logistic Regression algoritması kullanılmıştır.

Veri hazırlama aşamasında:
- Eksik veriler doldurulmuştur.
- Sayısal veriler StandardScaler ile ölçeklendirilmiştir.
- Kategorik veriler OneHotEncoder ile dönüştürülmüştür.
- Veri seti %80 eğitim ve %20 test olarak ayrılmıştır.

### Model Performansı

- Accuracy: %81,05
- Precision: %67,66
- Recall: %54,81
- F1-Score: %60,56
- ROC-AUC: %84,79

Eğitilen model `churn_model.pkl` dosyasına kaydedilmektedir.

## Sistem Özellikleri

- PostgreSQL veritabanından müşteri verilerini çekme
- Makine öğrenmesi modeli eğitme ve test etme
- Mevcut müşterilerin kayıp olasılığını tahmin etme
- Yeni müşteriler için tahmin yapma
- Tahmin sonuçlarını PostgreSQL veritabanına kaydetme
- Model performans metriklerini dashboard üzerinde gösterme
- Grafiklerle müşteri kaybı analizleri
- Flask API ve Swagger dokümantasyonu

## Kurulum ve Çalıştırma

### Gereksinimler

- Docker Desktop
- Python
- Git
- PostgreSQL

### 1. Projeyi bilgisayara indirme

```bash
git clone https://github.com/erdemcode/churn_prediction_project.git
cd churn_prediction_project
```

### 2. Python sanal ortamını oluşturma

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Gerekli kütüphaneleri yükleme

```bash
pip install -r requirements.txt
```

### 4. PostgreSQL veritabanını hazırlama

Docker Desktop üzerinden PostgreSQL container'ını başlatın.

`churn_prediction_db` isimli veritabanını oluşturun.

Ardından `schema.sql` dosyasını çalıştırarak gerekli tabloları oluşturun.

### 5. Müşteri verilerini yükleme

Kaggle üzerinden Telco Customer Churn veri setini indirin.

CSV dosyasını PostgreSQL container'ına kopyalayın ve `veri_aktar.sql` dosyasını çalıştırarak müşteri verilerini veritabanına aktarın.

### 6. Modeli eğitme

```bash
python model_egit.py
```

Bu işlem sonucunda:

- `churn_model.pkl`
- `model_metrics.json`

dosyaları oluşturulur. Ayrıca test tahminleri PostgreSQL veritabanına kaydedilir.

### 7. Flask uygulamasını çalıştırma

```bash
python app.py
```

Web arayüzüne aşağıdaki adres üzerinden ulaşabilirsiniz:

http://127.0.0.1:5000

Swagger API dokümantasyonu:

http://127.0.0.1:5000/apidocs

## Veritabanı Güvenliği

PostgreSQL bağlantı bilgileri ortam değişkenleri üzerinden alınabilir. Gerekli parola bilgileri GitHub deposunda paylaşılmamalıdır.

`.env` dosyası `.gitignore` içerisinde tutularak GitHub'a yüklenmesi engellenmiştir.

## Geliştirici

GitHub: https://github.com/erdemcode

## API Endpointleri

Projede Flask kullanarak aşağıdaki API endpointlerini oluşturdum.

| Endpoint | Method | Açıklama |
|---|---|---|
| `/` | GET | Ana web arayüzünü açar. |
| `/tahmin` | POST | Veritabanında kayıtlı müşterinin ayrılma tahminini yapar. |
| `/yeni-musteri-tahmin` | POST | Formdan girilen yeni müşteri bilgileriyle tahmin yapar. |
| `/api/metrics` | GET | Model performans metriklerini JSON formatında döndürür. |
| `/apidocs/` | GET | Swagger API dokümantasyonunu açar. |

### API Dokümantasyonu

Swagger arayüzüne aşağıdaki adres üzerinden erişilebilir:

http://localhost:5000/apidocs/

## Docker ile Çalıştırma

Projede Flask uygulamasını Docker kullanarak çalıştırdım.

PostgreSQL veritabanı `my-postgres` isimli ayrı bir Docker konteynerinde çalışmaktadır. Flask uygulamasını ise Docker Compose ile başlattım.

Öncelikle proje klasöründe `.env` dosyası oluşturdum ve veritabanı şifresini aşağıdaki şekilde tanımladım:

DB_PASSWORD=POSTGRESQL_SIFRENIZ

Daha sonra Flask uygulamasını aşağıdaki komutlarla başlattım:

```bash
docker compose up --build -d
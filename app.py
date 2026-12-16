
from flask import Flask, request, jsonify, render_template
from flasgger import Swagger
import joblib
import pandas as pd
import psycopg
import os
import json
from getpass import getpass

app = Flask(__name__)
print("CALISILAN KLASOR:", os.getcwd())
print("TEMPLATE KLASORU:", app.template_folder)
print("INDEX DOSYASI:", app.jinja_loader.searchpath)
swagger = Swagger(app)

# Egitilmis modeli yukle
model = joblib.load("churn_model.pkl")

# Veritabani baglanti bilgileri
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "churn_prediction_db"),
    "user": os.getenv("DB_USER", "churn_app"),
    "password": os.getenv("DB_PASSWORD") or getpass(
        "PostgreSQL sifrenizi girin: "
    )
}

# Modelin bekledigi ozellik isimleri
MODEL_SUTUNLARI = list(model.feature_names_in_)


# Ana sayfa
@app.route("/")
def ana_sayfa():
    return render_template("index.html")


# Dashboard metriklerini getir
@app.route("/api/metrics", methods=["GET"])
def metrikleri_getir():
    try:
        with open("model_metrics.json", "r", encoding="utf-8") as dosya:
            veriler = json.load(dosya)

        return jsonify(veriler)

    except FileNotFoundError:
        return jsonify({
            "hata": "Model metrikleri dosyasi bulunamadi."
        }), 404

    except Exception as hata:
        return jsonify({
            "hata": str(hata)
        }), 500


# Mevcut musteriyi veritabanindan bul ve tahmin yap
@app.route("/tahmin", methods=["POST"])
def tahmin_yap():
    try:
        gelen_veri = request.get_json()

        if not gelen_veri or not gelen_veri.get("customer_id"):
            return jsonify({
                "hata": "Lutfen musteri numarasi girin."
            }), 400

        customer_id = gelen_veri["customer_id"].strip()

        with psycopg.connect(**DB_CONFIG) as baglanti:
            with baglanti.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT *
                    FROM customers
                    WHERE customer_id = %s
                    """,
                    (customer_id,)
                )

                musteri = cursor.fetchone()

                if musteri is None:
                    return jsonify({
                        "hata": "Musteri bulunamadi."
                    }), 404

                sutun_isimleri = [
                    sutun.name
                    for sutun in cursor.description
                ]

                musteri_verisi = dict(
                    zip(sutun_isimleri, musteri)
                )

        # Modelin bekledigi ozellikleri sec
        tahmin_verisi = {
            sutun: musteri_verisi[sutun]
            for sutun in MODEL_SUTUNLARI
        }

        df = pd.DataFrame(
            [tahmin_verisi],
            columns=MODEL_SUTUNLARI
        )

        # Sayisal alanlari duzenle
        sayisal_sutunlar = [
            "senior_citizen",
            "tenure",
            "monthly_charges",
            "total_charges"
        ]

        for sutun in sayisal_sutunlar:
            df[sutun] = pd.to_numeric(
                df[sutun],
                errors="coerce"
            )

        # Tahmin yap
        tahmin = int(model.predict(df)[0])

        olasiliklar = model.predict_proba(df)[0]
        siniflar = list(model.classes_)
        ayrilma_indeksi = siniflar.index(1)
        ayrilma_olasiligi = float(
            olasiliklar[ayrilma_indeksi]
        )

        tahmin_metni = (
            "Ayrilacak" if tahmin == 1 else "Ayrilmayacak"
        )

        # Tahmin sonucunu veritabanina kaydet
        gercek_durum = int(
            musteri_verisi["churn"] == "Yes"
        )

        tahmin_sayisal = int(tahmin)

        with psycopg.connect(**DB_CONFIG) as baglanti:
            with baglanti.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO churn_predictions
                    (
                        customer_id,
                        actual_churn,
                        predicted_churn,
                        churn_probability
                    )
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (customer_id)
                    DO UPDATE SET
                        actual_churn = EXCLUDED.actual_churn,
                        predicted_churn = EXCLUDED.predicted_churn,
                        churn_probability = EXCLUDED.churn_probability
                    """,
                    (
                        customer_id,
                        gercek_durum,
                        tahmin_sayisal,
                        ayrilma_olasiligi
                    )
                )

        return jsonify({
            "customer_id": customer_id,
            "tahmin": tahmin_metni,
            "ayrilma_olasiligi": round(
                ayrilma_olasiligi, 4
            )
        })

    except Exception as hata:
        print("Mevcut musteri tahmin hatasi:", hata)

        return jsonify({
            "hata": str(hata)
        }), 500

# Yeni musteri bilgileriyle tahmin yap
@app.route("/yeni-musteri-tahmin", methods=["POST"])
def yeni_musteri_tahmin():
    try:
        gelen_veri = request.get_json()

        if not gelen_veri:
            return jsonify({
                "hata": "Musteri bilgileri gonderilmedi."
            }), 400

        eksik_sutunlar = [
            sutun
            for sutun in MODEL_SUTUNLARI
            if sutun not in gelen_veri
        ]

        if eksik_sutunlar:
            return jsonify({
                "hata": "Eksik bilgiler: " + ", ".join(
                    eksik_sutunlar
                )
            }), 400

        # Modelin bekledigi sirayla verileri hazirla
        tahmin_verisi = {
            sutun: gelen_veri[sutun]
            for sutun in MODEL_SUTUNLARI
        }

        df = pd.DataFrame(
            [tahmin_verisi],
            columns=MODEL_SUTUNLARI
        )

        # Sayisal alanlari sayiya donustur
        sayisal_sutunlar = [
            "senior_citizen",
            "tenure",
            "monthly_charges",
            "total_charges"
        ]

        for sutun in sayisal_sutunlar:
            df[sutun] = pd.to_numeric(
                df[sutun],
                errors="coerce"
            )

        if df[sayisal_sutunlar].isnull().any().any():
            return jsonify({
                "hata": "Sayisal alanlari kontrol edin."
            }), 400

        # Yeni musteri icin tahmin yap
        tahmin = int(model.predict(df)[0])

        olasiliklar = model.predict_proba(df)[0]
        siniflar = list(model.classes_)
        ayrilma_indeksi = siniflar.index(1)

        ayrilma_olasiligi = float(
            olasiliklar[ayrilma_indeksi]
        )

        tahmin_metni = (
            "Ayrilacak" if tahmin == 1 else "Ayrilmayacak"
        )

        return jsonify({
            "tahmin": tahmin_metni,
            "ayrilma_olasiligi": round(
                ayrilma_olasiligi, 4
            )
        })

    except Exception as hata:
        print("Yeni musteri tahmin hatasi:", hata)

        return jsonify({
            "hata": str(hata)
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )

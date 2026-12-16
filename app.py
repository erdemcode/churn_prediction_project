from flask import Flask, request, jsonify, render_template
from flasgger import Swagger
import joblib
import pandas as pd
import psycopg
import os
from getpass import getpass

app = Flask(__name__)
swagger = Swagger(app)

# Egitilmis modeli yukle
model = joblib.load("churn_model.pkl")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "churn_prediction_db"),
    "user": os.getenv("DB_USER", "churn_app"),
    "password": os.getenv("DB_PASSWORD") or getpass(
        "PostgreSQL sifrenizi girin: "
    )
}

@app.route("/", methods=["GET"])
def ana_sayfa():
    return render_template("index.html")


@app.route("/tahmin", methods=["POST"])
def tahmin():
    """
    Musteri kaybi tahmini yap
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            customer_id:
              type: string
              example: "7590-VHVEG"
    responses:
      200:
        description: Tahmin sonucu
    """
    veri = request.get_json()

    customer_id = veri.get("customer_id")

    if not customer_id:
        return jsonify({"hata": "customer_id zorunludur"}), 400

    with psycopg.connect(**DB_CONFIG) as baglanti:
        with baglanti.cursor() as imlec:
            imlec.execute(
                "SELECT * FROM customers WHERE customer_id = %s",
                (customer_id,)
            )

            satir = imlec.fetchone()
            sutunlar = [sutun.name for sutun in imlec.description]

    if satir is None:
        return jsonify({"hata": "Musteri bulunamadi"}), 404

    df = pd.DataFrame([satir], columns=sutunlar)

    df["monthly_charges"] = pd.to_numeric(
        df["monthly_charges"], errors="coerce"
    )
    df["total_charges"] = pd.to_numeric(
        df["total_charges"], errors="coerce"
    )

    X = df.drop(columns=["customer_id", "churn"])

    tahmin_sonucu = int(model.predict(X)[0])
    olasilik = float(model.predict_proba(X)[0][1])

    gercek_churn = int(df["churn"].map({
        "No": 0,
        "Yes": 1
    }).iloc[0])

    with psycopg.connect(**DB_CONFIG) as baglanti:
        with baglanti.cursor() as imlec:
            imlec.execute("""
                INSERT INTO churn_predictions
                (customer_id, actual_churn, predicted_churn, churn_probability)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (customer_id)
                DO UPDATE SET
                    actual_churn = EXCLUDED.actual_churn,
                    predicted_churn = EXCLUDED.predicted_churn,
                    churn_probability = EXCLUDED.churn_probability,
                    predicted_at = NOW();
            """, (
                customer_id,
                gercek_churn,
                tahmin_sonucu,
                round(olasilik, 5)
            ))

    return jsonify({
        "customer_id": customer_id,
        "tahmin": "Ayrilacak" if tahmin_sonucu == 1 else "Ayrilmayacak",
        "ayrilma_olasiligi": round(olasilik, 4)
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
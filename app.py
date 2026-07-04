from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime, timedelta
from config import DB_PATH, HOST, PORT, DEBUG, SECRET_KEY
import sqlite3

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY

# status perangkat
device = {
    "device": True,
    "dht11": True,
    "mq135": True
}

# status koneksi esp8266
esp_status = {
    "connected": False,
    "last_ping": "-"
}

# ujicoba sensor
sensor = {
    "temperature": 28.5,
    "humidity": 65,
    "gas": 320
}

# status suhu
def temperature_status(temp):
    if temp < 20:
        return "Dingin"
    elif temp <= 30:
        return "Normal"
    else:
        return "Panas"

# status kelembapan
def humidity_status(humidity):
    if humidity < 40:
        return "Kering"
    elif humidity <= 70:
        return "Normal"
    else:
        return "Lembap"

# status gas
def gas_status(gas):
    if gas <= 400:
        return "Baik"
    elif gas <= 700:
        return "Siaga"
    else:
        return "Bahaya"

# status kualitas udara
def air_quality():
    suhu = sensor["temperature"]
    hum = sensor["humidity"]
    gas = sensor["gas"]

    if gas > 700 or suhu > 40 or hum > 85 or hum < 25:
        return (
            "BAHAYA",
            "Kondisi udara tidak aman. Segera lakukan tindakan."
        )
    elif gas > 400 or suhu > 30 or hum > 70 or hum < 40:
        return (
            "SIAGA",
            "Kondisi udara perlu diperhatikan."
        )
    else:
        return (
            "AMAN",
            "Seluruh parameter berada dalam kondisi normal."
        )

# koneksi ke sqlite
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# bikin tabel kalau belum ada
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT DEFAULT (datetime('now', 'localtime')),
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            gas REAL NOT NULL,
            status TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notification_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT DEFAULT (datetime('now', 'localtime')),
            status TEXT NOT NULL,
            keterangan TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# kontrol seluruh alatnya
@app.route("/control/device", methods=["POST"])
def control_device():
    state = request.form.get("state")
    if state == "on":
        device["device"] = True
        device["dht11"] = True
        device["mq135"] = True
    else:
        device["device"] = False
        device["dht11"] = False
        device["mq135"] = False

    return redirect(url_for("index") + "#kontrol")

# kontrol dht11
@app.route("/control/dht11", methods=["POST"])
def control_dht11():
    if not device["device"]:
        return redirect(url_for("index") + "#kontrol")

    state = request.form.get("state")
    device["dht11"] = (state == "on")
    return redirect(url_for("index") + "#kontrol")

# kontrol mq135
@app.route("/control/mq135", methods=["POST"])
def control_mq135():
    if not device["device"]:
        return redirect(url_for("index") + "#kontrol")
    state = request.form.get("state")
    device["mq135"] = (state == "on")
    return redirect(url_for("index") + "#kontrol")

# status notifikasi terakhir
last_status = None
last_popup = None
def is_esp_online():
    if esp_status["last_ping"] == "-":
        return False
    try:
        last = datetime.strptime(
            esp_status["last_ping"],
            "%d-%m-%Y %H:%M:%S"
        )
    except Exception:
        return False
    return (datetime.now() - last) < timedelta(seconds=10)

@app.route("/api/sensor", methods=["POST"])
def api_sensor():
    print("=== DATA MASUK KE FLASK ===")
    print(request.get_json())
    
    global last_status

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "error"}), 400

    try:
        sensor["temperature"] = float(data.get("temperature", sensor["temperature"]))
        sensor["humidity"] = float(data.get("humidity", sensor["humidity"]))
        sensor["gas"] = float(data.get("gas", sensor["gas"]))
    except (ValueError, TypeError):
        return jsonify({"status": "error", "message": "invalid format"}), 400

    esp_status["connected"] = True
    esp_status["last_ping"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    status, keterangan = air_quality()

    conn = get_db()
    cursor = conn.cursor()

    # simpan data sensor
    cursor.execute("""
        INSERT INTO sensor_data (temperature, humidity, gas, status)
        VALUES (?, ?, ?, ?)
    """, (sensor["temperature"], sensor["humidity"], sensor["gas"], status))

    # simpan notifikasi hanya jika berubah
    if last_status is None or status != last_status:
        cursor.execute("""
            INSERT INTO notification_history (status, keterangan)
            VALUES (?, ?)
        """, (status, keterangan))

        last_status = status

    conn.commit()
    conn.close()

    return jsonify({"status": "success"})

# API status terbaru
@app.route("/api/status")
def api_status():
    kualitas, keterangan = air_quality()
    return jsonify({
        "temperature": sensor["temperature"],
        "humidity": sensor["humidity"],
        "gas": sensor["gas"],
        "temperature_status": temperature_status(sensor["temperature"]),
        "humidity_status": humidity_status(sensor["humidity"]),
        "gas_status": gas_status(sensor["gas"]),
        "air_quality": kualitas,
        "description": keterangan,
        "device": device["device"],
        "esp_connected": is_esp_online(),
        "last_update": esp_status["last_ping"]
    })

# API riwayat sensor
@app.route("/api/history")
def api_history():
    return jsonify(get_sensor_history())

# API riwayat notifikasi
@app.route("/api/notification")
def api_notification():
    return jsonify(get_notification_history())

# API notifikasi terbaru
@app.route("/api/latest_notification")
def latest_notification():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT waktu, status, keterangan
        FROM notification_history
        ORDER BY id DESC
        LIMIT 1
    """)
    row = cursor.fetchone()
    conn.close()
    if row:
        return jsonify(dict(row))
    return jsonify({})

# API data grafik
@app.route("/api/chart")
def api_chart():
    labels, suhu, hum, gas = get_chart_data()
    return jsonify({
        "labels": labels,
        "temperature": suhu,
        "humidity": hum,
        "gas": gas
    })

# API status kontrol alat dibaca oleh esp8266
@app.route("/api/device", methods=["GET"])
def api_device():
    return jsonify({
        "device": device["device"],
        "dht11": device["dht11"],
        "mq135": device["mq135"],
        "esp_connected": is_esp_online(),
        "last_ping": esp_status["last_ping"]
    })

# ambil riwayat dari sqlite
def get_sensor_history():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                waktu,
                temperature AS suhu,
                humidity AS kelembapan,
                gas,
                status
            FROM sensor_data
            ORDER BY id DESC
            LIMIT 20
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except sqlite3.Error as err:
        print(f"SQLite Error: {err}")
        return []

# ambil riwayat notifikasi
def get_notification_history():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                waktu,
                status,
                keterangan
            FROM notification_history
            ORDER BY id DESC
            LIMIT 20
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except sqlite3.Error as err:
        print(f"SQLite Error: {err}")
        return []

# data grafik
def get_chart_data():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                waktu,
                temperature,
                humidity,
                gas
            FROM sensor_data
            ORDER BY id DESC
            LIMIT 20
        """)
        rows = cursor.fetchall()
        conn.close()

        rows.reverse()

        labels = []
        suhu = []
        kelembapan = []
        gas = []

        for row in rows:
            labels.append(row["waktu"])
            suhu.append(row["temperature"])
            kelembapan.append(row["humidity"])
            gas.append(row["gas"])

        return labels, suhu, kelembapan, gas

    except sqlite3.Error as err:
        print(f"SQLite Error: {err}")
        return [], [], [], []

# update dashboard dari database
def dashboard_data():
    kualitas, keterangan = air_quality()
    labels, suhu_chart, hum_chart, gas_chart = get_chart_data()

    return {
        "temperature": sensor["temperature"],
        "humidity": sensor["humidity"],
        "gas": sensor["gas"],
        "temp_status": temperature_status(sensor["temperature"]),
        "humidity_status": humidity_status(sensor["humidity"]),
        "gas_status": gas_status(sensor["gas"]),
        "air_quality_status": kualitas,
        "air_quality_note": keterangan,
        "last_update": esp_status["last_ping"],
        "device_on": device["device"],
        "dht_on": device["dht11"],
        "mq_on": device["mq135"],
        "sensor_history": get_sensor_history(),
        "notification_history": get_notification_history(),
        "chart_labels": labels,
        "chart_temperature": suhu_chart,
        "chart_humidity": hum_chart,
        "chart_gas": gas_chart,
        "esp_connected": is_esp_online(),
        "last_ping": esp_status["last_ping"]
}

# halaman dashboard
@app.route("/")
def index():
    data = dashboard_data()
    return render_template("index.html", **data)

# menjalankan flask
if __name__ == "__main__":
    init_db()
    app.run(host=HOST, port=PORT, debug=DEBUG)
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DB_PATH = str(DATABASE_DIR / "air_quality_monitor.db")

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 5000))  # penting untuk Render
DEBUG = False  # wajib False untuk production

SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "air-quality-monitoring-secret-key"
)
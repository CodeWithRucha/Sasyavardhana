"""App settings. Secret values are read from the .env file (see .env.example)."""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    PORT = int(os.getenv("PORT", "5001"))
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"  # set to 1 when served over HTTPS

    # MongoDB
    MONGO_URI = os.getenv("MONGO_URI")
    FARM_DB_NAME = "farm_planner"   # users, farms, consultants, schedules, alerts, ...
    SHOP_DB_NAME = "agrishield"     # products, reviews, orders

    # External APIs
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    LANGFLOW_BASE_URL = os.getenv("LANGFLOW_BASE_URL", "https://api.langflow.astra.datastax.com")
    LANGFLOW_ID = os.getenv("LANGFLOW_ID")
    LANGFLOW_FLOW_ID = os.getenv("LANGFLOW_FLOW_ID")
    LANGFLOW_TOKEN = os.getenv("LANGFLOW_TOKEN")

    # Files and folders
    MODEL_DIR = BASE_DIR / "ml_models"
    UPLOAD_FOLDER = BASE_DIR / "instance" / "uploads"                 # grape leaf photos (not public)
    APPLE_UPLOAD_FOLDER = BASE_DIR / "app" / "static" / "uploads"     # apple photos (shown back to the user)
    PDF_FOLDER = BASE_DIR / "instance" / "pdfs"                       # generated farm plans
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}

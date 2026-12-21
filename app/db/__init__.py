"""Shared MongoDB connection. The client connects lazily on first use."""
from pymongo import MongoClient

from app.config import Config

client = MongoClient(Config.MONGO_URI or "mongodb://localhost:27017")
farm_db = client[Config.FARM_DB_NAME]
shop_db = client[Config.SHOP_DB_NAME]

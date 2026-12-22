"""Creates the Flask app and connects all the parts together."""
import secrets
from datetime import datetime

from bson import ObjectId
from flask import Flask
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS

from app.config import Config


class MongoJSONProvider(DefaultJSONProvider):
    """Lets jsonify() handle MongoDB ObjectIds and datetimes."""

    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def create_app(config_class=Config, init_database=True):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json = MongoJSONProvider(app)
    CORS(app)

    if not app.config["MONGO_URI"]:
        app.logger.warning("MONGO_URI is not set in .env - the database will not work.")
    if not app.config["SECRET_KEY"]:
        app.logger.warning("SECRET_KEY is not set in .env - using a random key, so users are logged out on every restart.")
        app.config["SECRET_KEY"] = secrets.token_hex(32)

    for folder in (config_class.UPLOAD_FOLDER, config_class.PDF_FOLDER):
        folder.mkdir(parents=True, exist_ok=True)

    _register_template_helpers(app)
    _register_blueprints(app)

    if init_database:
        _init_database()

    return app


def _register_blueprints(app):
    from app.routes import auth, chatbot, consultant, disease, farm, grape_variety, main, shop, weather

    for module in (main, auth, disease, weather, grape_variety, chatbot, farm, consultant, shop):
        app.register_blueprint(module.bp)


def _register_template_helpers(app):
    @app.context_processor
    def inject_globals():
        from flask import session
        cart = session.get("cart", {}) or {}
        cart_count = sum(item.get("quantity", 0) for item in cart.values() if isinstance(item, dict))
        return {"now": datetime.now(), "cart_count": cart_count}

    @app.template_filter("timestamp_to_time")
    def timestamp_to_time(unix_timestamp):
        """Convert Unix timestamp to formatted time HH:MM"""
        try:
            return datetime.utcfromtimestamp(unix_timestamp).strftime("%H:%M")
        except Exception:
            return "--:--"


def _init_database():
    """Create indexes and load starter data the first time the app runs."""
    from app.db.farm_planner import init_grape_varieties
    from app.db.sample_data import load_sample_data, remove_retired_products
    from app.db.shop import init_db, products_collection

    init_db()
    init_grape_varieties()
    if products_collection.count_documents({}) == 0:
        print("No products found. Loading sample data...")
        load_sample_data()
    remove_retired_products()

"""Loads the ML models from ml_models/ the first time each one is needed.

Loading lazily means the website still starts when a model file is missing;
only the feature that needs that model returns an error.
"""
import os
import pickle
from functools import lru_cache

import joblib

from app.config import Config

os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")  # hide TensorFlow oneDNN warnings


def _path(filename):
    path = Config.MODEL_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Model file not found: ml_models/{filename}. See README.md > ML models.")
    return path


@lru_cache(maxsize=None)
def get_grape_disease_model():
    """CNN that classifies grape leaf photos (Black Rot, Leaf Blight, Healthy, ESCA)."""
    from tensorflow.keras.models import load_model
    model = load_model(_path("grape_disease_model.h5"))
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    return model


@lru_cache(maxsize=None)
def get_apple_disease_model():
    """CNN that classifies apple photos (Blotch, Healthy, Rotten, Scab)."""
    import tensorflow as tf
    return tf.keras.models.load_model(_path("apple_disease_model.h5"))


@lru_cache(maxsize=None)
def get_weather_disease_model():
    """Predicts likely grape disease from weather readings."""
    from tensorflow.keras.models import load_model
    return load_model(_path("weather_disease_model.h5"))


@lru_cache(maxsize=None)
def get_weather_scaler():
    """StandardScaler used on the weather readings before get_weather_disease_model()."""
    return joblib.load(_path("weather_scaler.pkl"))


@lru_cache(maxsize=None)
def get_grape_variety_model():
    """Recommends a grape variety from weather and soil data."""
    with open(_path("grape_variety_model.pkl"), "rb") as f:
        return pickle.load(f)

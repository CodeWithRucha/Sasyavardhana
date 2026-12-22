"""Grape leaf disease detection from photos."""
import base64
import binascii
import logging
import os
import uuid

import numpy as np
from flask import Blueprint, jsonify, render_template, request

from app.config import Config
from app.ml.disease_info import class_names, disease_info
from app.ml.image_checks import MIN_CONFIDENCE, is_grape_leaf_image, preprocess_image
from app.ml.loader import get_grape_disease_model

bp = Blueprint("disease", __name__)
log = logging.getLogger(__name__)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


@bp.route('/disease-detection')
def indexDis():
    return render_template('disease/selection.html', diseases=class_names)

@bp.route('/disease-grape')
def grapeDis():
    return render_template('disease/grape.html', diseases=class_names)

@bp.route('/predict', methods=['POST'])
def predict():
    """Diagnose an uploaded photo (form field "file")."""
    file = request.files.get('file')
    if not file or file.filename == '':
        return jsonify({'error': 'Please choose a photo first.', 'is_leaf': False})
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({'error': 'The file must be an image (JPG, PNG or WEBP).', 'is_leaf': False})

    filepath = _temp_path(ext)
    file.save(filepath)
    return jsonify(_diagnose(filepath))


@bp.route('/capture', methods=['POST'])
def capture():
    """Diagnose a camera snapshot sent as a base64 data URL in JSON {"image": "data:image/jpeg;base64,..."}."""
    data = request.get_json(silent=True) or {}
    try:
        image_bytes = base64.b64decode(str(data.get('image', '')).split(',')[-1], validate=True)
    except (binascii.Error, ValueError):
        image_bytes = b''
    if not image_bytes:
        return jsonify({'error': 'No camera image received. Please try again.', 'is_leaf': False})

    filepath = _temp_path('jpg')
    with open(filepath, 'wb') as f:
        f.write(image_bytes)
    return jsonify(_diagnose(filepath))


def _temp_path(ext):
    # Random name: never trust the uploaded file name (it could contain "../")
    return os.path.join(str(Config.UPLOAD_FOLDER), f"{uuid.uuid4().hex}.{ext}")


def _diagnose(filepath):
    """Run the leaf check and the model on one saved image, then delete it."""
    try:
        is_leaf, leaf_message = is_grape_leaf_image(filepath)
        if not is_leaf:
            return {'prediction': 'Unsupported', 'confidence': 0.0, 'message': leaf_message, 'is_leaf': False}

        pred = get_grape_disease_model().predict(preprocess_image(filepath), verbose=0)[0]
        idx = int(np.argmax(pred))
        disease, confidence = class_names[idx], float(pred[idx])
        probabilities = {name: round(float(p), 4) for name, p in zip(class_names, pred)}

        if confidence < MIN_CONFIDENCE:
            return {
                'prediction': 'Unsupported', 'confidence': confidence, 'is_leaf': False,
                'probabilities': probabilities,
                'message': ("We could not identify this leaf with confidence. Take a sharp, close photo of one "
                            "leaf (top side) in daylight and try again."),
            }

        info = disease_info.get(disease, {})
        message = ("This grape leaf looks healthy." if disease == 'Healthy'
                   else f"This grape leaf appears to have {disease}.")
        return {
            'prediction': disease,
            'confidence': confidence,
            'message': f"{message} Confidence: {confidence:.0%}.",
            'is_leaf': True,
            'probabilities': probabilities,
            'disease_info': {
                'symptoms': info.get('symptoms', []),
                'pesticides': info.get('pesticides', []),
                'prevention': info.get('prevention', []),
            },
        }
    except FileNotFoundError as e:
        return {'error': str(e), 'is_leaf': True}
    except Exception:
        log.exception("Disease prediction failed")
        return {'error': 'Something went wrong while analysing the photo. Please try again.', 'is_leaf': True}
    finally:
        try:
            os.remove(filepath)
        except OSError:
            pass

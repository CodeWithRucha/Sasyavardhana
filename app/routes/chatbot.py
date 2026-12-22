"""AI farm assistant: text and photo questions are answered by Google Gemini."""
import base64
import io
import json
import logging

import requests
from flask import Blueprint, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError

from app.config import Config

bp = Blueprint("chatbot", __name__)
log = logging.getLogger(__name__)

LANGUAGE_NAMES = {
    "en": "English", "hi": "Hindi", "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada",
    "ta": "Tamil", "te": "Telugu", "ml": "Malayalam", "bn": "Bengali", "pa": "Punjabi",
}

SYSTEM_PROMPT = (
    "You are the Sasyavardhana farm assistant, an agronomy expert for grape growers in India. "
    "Help with grape diseases (black rot, leaf blight, ESCA, downy and powdery mildew and others), "
    "pests, nutrition, irrigation, pruning, spraying schedules, harvest and general farm care. "
    "When a photo is given, describe what you see, name the most likely problem, say how sure you are, "
    "and give practical treatment and prevention steps. Prefer integrated pest management and safe "
    "pesticide use; mention dosage only as typical label ranges and tell the farmer to follow the label "
    "and local agriculture officer advice. If a question is not about farming, answer briefly and steer "
    "back to farming. Keep answers short and practical: a one-line summary, then bullet points. "
    "Use simple words. Reply in {language}."
)
MAX_HISTORY_TURNS = 10
MAX_IMAGE_SIDE = 1280


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_IMAGE_EXTENSIONS


@bp.route('/chatbot')
def chatbot():
    return render_template('chatbot/chat.html')


@bp.route('/api/chat', methods=['POST'])
def chat():
    if request.content_type and 'multipart/form-data' in request.content_type:
        form = request.form
        message = (form.get('message') or '').strip()
        language = form.get('language') or form.get('lang') or 'en'
        history = _parse_history(form.get('history'))
        file = request.files.get('image') or request.files.get('file')
    else:
        data = request.get_json(silent=True) or {}
        message = (data.get('message') or '').strip()
        language = data.get('language') or data.get('lang') or 'en'
        history = _parse_history(data.get('history'))
        file = None

    if file and not file.filename:
        file = None
    if not message and not file:
        return jsonify({"error": "Please type a question or attach a photo."}), 400
    if file and not allowed_file(file.filename):
        return jsonify({"error": "Please upload a JPG, PNG or WEBP image."}), 400
    if not Config.GEMINI_API_KEY:
        return jsonify({"error": "The AI assistant is not set up yet (GEMINI_API_KEY is missing in .env)."}), 503

    parts = []
    if file:
        try:
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": _image_to_base64(file)}})
        except (UnidentifiedImageError, OSError):
            return jsonify({"error": "That file could not be read as an image."}), 400
    parts.append({"text": message or "Please look at this photo of my crop and tell me what is wrong and what to do."})

    try:
        reply = ask_gemini(parts, history, language)
    except GeminiError as e:
        return jsonify({"error": str(e)}), 502
    return jsonify({"response": reply})


class GeminiError(Exception):
    pass


def ask_gemini(parts, history, language):
    """Send one user turn (plus earlier turns) to Gemini and return the reply text."""
    lang_name = LANGUAGE_NAMES.get(language.split('-')[0].lower(), language)
    contents = history + [{"role": "user", "parts": parts}]
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT.format(language=lang_name)}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 1024},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{Config.GEMINI_MODEL}:generateContent"
    try:
        resp = requests.post(url, headers={"x-goog-api-key": Config.GEMINI_API_KEY}, json=payload, timeout=60)
    except requests.RequestException as e:
        log.warning("Gemini request failed: %s", e)
        raise GeminiError("Could not reach the AI service. Check your internet connection and try again.")

    data = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else {}
    if resp.status_code != 200:
        detail = (data.get('error') or {}).get('message', resp.text[:200])
        log.warning("Gemini error %s: %s", resp.status_code, detail)
        if resp.status_code in (400, 403) and 'API key' in detail:
            raise GeminiError("The Gemini API key is invalid. Update GEMINI_API_KEY in .env.")
        if resp.status_code == 404:
            raise GeminiError(f"The Gemini model '{Config.GEMINI_MODEL}' is not available. Set GEMINI_MODEL in .env.")
        if resp.status_code == 429:
            raise GeminiError("The AI service is busy (quota reached). Please try again in a minute.")
        raise GeminiError("The AI service returned an error. Please try again.")

    try:
        candidate = data['candidates'][0]
        text = ''.join(p.get('text', '') for p in candidate['content']['parts']).strip()
    except (KeyError, IndexError, TypeError):
        text = ''
    if not text:
        raise GeminiError("The AI could not answer that. Try rephrasing your question.")
    return text


def _image_to_base64(file):
    img = Image.open(io.BytesIO(file.read()))
    img = img.convert('RGB')
    img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=88)
    return base64.b64encode(buf.getvalue()).decode('ascii')


def _parse_history(raw):
    """Accept earlier turns as [{"role": "user"|"model"|"bot", "text": "..."}] (JSON string or list)."""
    if not raw:
        return []
    try:
        items = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return []
    turns = []
    for item in items[-MAX_HISTORY_TURNS * 2:] if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        text = str(item.get('text') or item.get('content') or '').strip()[:4000]
        if not text:
            continue
        role = 'user' if item.get('role') == 'user' else 'model'
        turns.append({"role": role, "parts": [{"text": text}]})
    while turns and turns[0]['role'] != 'user':  # Gemini expects the first turn to be the user's
        turns.pop(0)
    return turns

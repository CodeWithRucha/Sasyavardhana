"""Farming chatbot: text questions go to Langflow, photos go to Gemini."""
import base64
import io

import requests
from flask import Blueprint, jsonify, render_template, request
from PIL import Image

from app.config import Config

bp = Blueprint("chatbot", __name__)

LANGFLOW_ID = Config.LANGFLOW_ID
FLOW_ID = Config.LANGFLOW_FLOW_ID
BASE_API_URL = Config.LANGFLOW_BASE_URL
TOKEN = Config.LANGFLOW_TOKEN
GEMINI_API_KEY = Config.GEMINI_API_KEY


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_IMAGE_EXTENSIONS


@bp.route('/chatbot')
def chatbot():
    return render_template('chatbot/chat.html')

@bp.route('/api/chat', methods=['POST'])
def chat():
    try:
        # Get message from form data or JSON
        if request.content_type and 'multipart/form-data' in request.content_type:
            message = request.form.get('message', '')
            file = request.files.get('file')
        else:
            data = request.get_json()
            message = data.get('message', '')
            file = None

        if not message and not file:
            return jsonify({"error": "Empty message and no file provided"}), 400

        # If there's a file, process it with Gemini
        if file and allowed_file(file.filename):
            return process_image_with_gemini(file, message)

        # If no file, process text with Langflow
        return process_text_with_langflow(message)

    except Exception as e:
        return jsonify({
            "error": "Server Error",
            "details": str(e)
        }), 500

def process_text_with_langflow(message):
    url = f"{BASE_API_URL}/lf/{LANGFLOW_ID}/api/v1/run/{FLOW_ID}"
    
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "input_value": message,
        "output_type": "chat",
        "input_type": "chat"
    }

    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        response_data = response.json()
        try:
            message_text = response_data['outputs'][0]['outputs'][0]['results']['message']['text']
            return jsonify({"response": message_text})
        except (KeyError, IndexError) as e:
            return jsonify({
                "error": "Response Processing Error",
                "details": f"Could not extract message from API response: {str(e)}"
            }), 500
    else:
        return jsonify({
            "error": "API Error",
            "details": f"Error {response.status_code}: {response.text}"
        }), response.status_code

def process_image_with_gemini(file, query):
    try:
        # Read and process image
        img_bytes = file.read()
        img = Image.open(io.BytesIO(img_bytes))
        
        # Convert image to base64 for API request
        buffered = io.BytesIO()
        img.save(buffered, format="JPEG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        # Prepare the API request
        api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{Config.GEMINI_MODEL}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        }
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": query if query else "What's in this image?"},
                        {
                            "inline_data": {
                                "mime_type": "image/jpeg",
                                "data": img_base64
                            }
                        }
                    ]
                }
            ]
        }
        
        # Make the API request
        response = requests.post(api_url, headers=headers, json=payload)
        response_json = response.json()
        
        # Extract the generated text
        try:
            generated_text = response_json['candidates'][0]['content']['parts'][0]['text']
        except (KeyError, IndexError):
            generated_text = "Error extracting response from API"
            if 'error' in response_json:
                generated_text += f": {response_json['error']['message']}"

        return jsonify({
            'response': generated_text,
            'image': img_base64
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

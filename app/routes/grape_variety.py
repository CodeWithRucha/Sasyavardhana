"""Recommends a grape variety from local weather and soil data."""
import pandas as pd
import requests
from flask import Blueprint, jsonify, render_template, request

from app.config import Config
from app.ml.loader import get_grape_variety_model

bp = Blueprint("grape_variety", __name__)

# OpenWeather API key
API_KEY1 = Config.OPENWEATHER_API_KEY


def _gemini_model():
    """Gemini client used for variety descriptions (imported only when needed)."""
    import google.generativeai as genai
    genai.configure(api_key=Config.GEMINI_API_KEY)
    return genai.GenerativeModel(Config.GEMINI_MODEL)


@bp.route('/grapetyperec')
def grapetyperec():
    return render_template('grape_variety/index.html')

def get_grape_description(variety_name):
    """Use Gemini API to get a detailed description of a grape variety."""
    try:
        prompt = f"""Provide a detailed description of the grape variety '{variety_name}' for wine production. 
        Include information about its origin, flavor profile, growing conditions, and common wine styles.
        Keep the description to 2-3 sentences, focusing on the most important characteristics."""
        
        response = _gemini_model().generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error getting description from Gemini API: {str(e)}")
        # Fallback to basic descriptions if API fails
        fallback_descriptions = {
            "Cabernet Sauvignon": "A robust red grape variety known for its deep color, full body, and structured tannins. Thrives in moderate to warm climates.",
            "Chardonnay": "A versatile white grape that produces wines ranging from crisp and mineral-driven to rich and buttery. Adaptable to various climates.",
            "Pinot Noir": "A delicate red variety that produces elegant wines with red fruit flavors. Prefers cooler climates with moderate sunlight.",
            "Bangalore Blue": "A South Indian variety of Concord grapes, known for its sweet, musky flavor. Well-adapted to tropical conditions."
        }
        return fallback_descriptions.get(variety_name, "A grape variety used in wine production.")

def get_growing_recommendations(variety_name):
    """Use Gemini API to get growing recommendations for a grape variety."""
    try:
        prompt = f"""Provide specific growing recommendations for the grape variety '{variety_name}' for vineyard management.
        Include key information about soil preferences, climate needs, pruning techniques, and disease management.
        Keep the recommendations to 2-3 sentences, focusing on the most practical advice."""
        
        response = _gemini_model().generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error getting recommendations from Gemini API: {str(e)}")
        # Fallback to basic recommendations if API fails
        fallback_recommendations = {
            "Cabernet Sauvignon": "Plant in well-draining soils with full sun exposure. Requires regular pruning to control vigor and yield. Water moderately and apply balanced fertilization.",
            "Chardonnay": "Plant in limestone-rich soils when possible. Moderate water needs with good drainage. Manage canopy to control sun exposure based on desired wine style.",
            "Pinot Noir": "Requires careful site selection with good drainage and moderate temperatures. Sensitive to wind and frost; consider protection if needed. Careful canopy management is essential.",
            "Bangalore Blue": "Grows well in tropical and subtropical climates. Plant in well-draining loamy soil with regular water during growing season. Trellising helps with air circulation and managing the vigorous growth."
        }
        return fallback_recommendations.get(variety_name, "Plant in suitable soil with proper drainage and appropriate climate conditions for this variety.")

@bp.route('/predictgrp', methods=['POST'])
def predictgrp():
    data = request.json
    
    # Extract data from request
    weather_data = data['weather']
    soil_data = data['soil']
    
    # Create a DataFrame with the input data
    input_data = {
        "Temperature (°C)": weather_data['temp'],
        "Min Temperature (°C)": weather_data['temp_min'],
        "Max Temperature (°C)": weather_data['temp_max'],
        "Humidity (%)": weather_data['humidity'],
        "Pressure (hPa)": weather_data['pressure'],
        "Weather Condition": weather_data['condition'],
        "Wind Speed (m/s)": weather_data['wind_speed'],
        "Wind Direction (°)": weather_data['wind_deg'],
        "Soil pH": soil_data['ph'],
        "Soil Moisture (%)": soil_data['moisture'],
        "N (Nitrogen)": soil_data['nitrogen'],
        "P (Phosphorus)": soil_data['phosphorus'],
        "K (Potassium)": soil_data['potassium'],
        "Type of Soil": soil_data['type']
    }
    
    # Check if input is valid for grape cultivation
    is_valid = validate_parameters(input_data)
    
    if not is_valid['valid']:
        return jsonify({
            'success': False,
            'message': is_valid['message']
        })
    
    # Create DataFrame from input_data
    df = pd.DataFrame([input_data])
    
    # Make prediction
    try:
        prediction = get_grape_variety_model().predict(df)
        predicted_variety = prediction[0]
        
        # Get description and recommendations from Gemini API
        description = get_grape_description(predicted_variety)
        recommendations = get_growing_recommendations(predicted_variety)
        
        return jsonify({
            'success': True,
            'variety': predicted_variety,
            'description': description,
            'recommendations': recommendations
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f"Prediction error: {str(e)}"
        })

@bp.route('/get_weatherforg', methods=['POST'])
def get_weatherforg():
    data = request.json
    lat = data['lat']
    lon = data['lon']
    
    # Call OpenWeather API
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY1}&units=metric"
    
    try:
        response = requests.get(url)
        weather_data = response.json()
        
        if response.status_code == 200:
            return jsonify({
                'success': True,
                'data': {
                    'temp': weather_data['main']['temp'],
                    'temp_min': weather_data['main']['temp_min'],
                    'temp_max': weather_data['main']['temp_max'],
                    'humidity': weather_data['main']['humidity'],
                    'pressure': weather_data['main']['pressure'],
                    'condition': weather_data['weather'][0]['main'],
                    'wind_speed': weather_data['wind']['speed'],
                    'wind_deg': weather_data['wind']['deg']
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': f"Weather API Error: {weather_data.get('message', 'Unknown error')}"
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f"Error fetching weather data: {str(e)}"
        })

def validate_parameters(data):
    """Validate if the climate and soil parameters are suitable for grape cultivation"""
    
    # Define acceptable ranges for grape cultivation
    valid_ranges = {
        "Temperature (°C)": (10, 38),
        "Humidity (%)": (15, 95),  # air humidity; the model was trained on about 20-90%
        "Soil pH": (4.5, 8.5),
        "Soil Moisture (%)": (10, 60),
        "N (Nitrogen)": (50, 300),
        "P (Phosphorus)": (10, 150),
        "K (Potassium)": (50, 250)
    }
    
    # Check each parameter
    for param, (min_val, max_val) in valid_ranges.items():
        if data[param] < min_val or data[param] > max_val:
            return {
                'valid': False,
                'message': f"Invalid {param}: Value {data[param]} is outside the acceptable range ({min_val} - {max_val}) for grape cultivation."
            }
    
    # Check soil type
    valid_soil_types = ["Sandy", "Clayey", "Loamy", "Laterite", "Black"]
    if data["Type of Soil"] not in valid_soil_types:
        return {
            'valid': False,
            'message': f"Invalid soil type: {data['Type of Soil']}. Must be one of {', '.join(valid_soil_types)}."
        }
    
    # Check weather condition
    unsuitable_conditions = ["Thunderstorm", "Snow", "Tornado", "Hurricane", "Blizzard"]
    if data["Weather Condition"] in unsuitable_conditions:
        return {
            'valid': False,
            'message': f"Unsuitable weather condition: {data['Weather Condition']} is not appropriate for grape cultivation."
        }
    
    return {'valid': True}

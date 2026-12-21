"""Weather pages, farming advice from weather, and weather-based disease prediction."""
import numpy as np
import requests
from flask import Blueprint, jsonify, render_template, request

from app.config import Config
from app.ml.disease_info import get_disease_recommendations
from app.ml.loader import get_weather_disease_model, get_weather_scaler

bp = Blueprint("weather", __name__)

API_KEY = Config.OPENWEATHER_API_KEY


@bp.route('/weather1')
def weather1():
    return render_template('weather/weather.html')


@bp.route('/disease_weather')
def disease_weather():
    return render_template('weather/disease_forecast.html')

@bp.route('/get_weather', methods=['POST'])
def get_weather():
    data = request.json
    
    if 'lat' in data and 'lon' in data:
        # Get weather by coordinates
        lat = data['lat']
        lon = data['lon']
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
    elif 'city' in data:
        # Get weather by city name
        city = data['city']
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    else:
        return jsonify({"error": "Invalid request parameters"}), 400
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        weather_data = response.json()
        
        # Process the data and add farming recommendations
        farming_recommendations = get_farming_recommendations(weather_data)
        
        # Combine weather data with farming recommendations
        result = {
            "weather": weather_data,
            "farming_recommendations": farming_recommendations
        }
        
        return jsonify(result)
    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            return jsonify({"error": "Location not found"}), 404
        return jsonify({"error": f"API Error: {str(e)}"}), response.status_code
    except Exception as e:
        return jsonify({"error": f"Server Error: {str(e)}"}), 500

@bp.route('/predict_disease', methods=['POST'])
def predict_disease():
    data = request.json
    
    try:
        # Extract weather data
        temp = data['temp']
        humidity = data['humidity']
        wind_speed = data['wind_speed']
        precipitation = data['precipitation']
        
        # Prepare input for the model
        numerical_features = np.array([[temp, humidity, wind_speed, precipitation, 0]])
        
        # Scale the numerical features
        numerical_features_scaled = get_weather_scaler().transform(numerical_features)
        
        # Ensure the input shape matches model expectations
        if numerical_features_scaled.shape[1] != 5:
            raise ValueError(f"Expected 5 input features, but got {numerical_features_scaled.shape[1]} features.")
        
        # Make prediction
        prediction = get_weather_disease_model().predict(numerical_features_scaled)
        
        # Get the predicted disease
        disease_index = np.argmax(prediction, axis=1)[0]
        
        # Map the disease index to the disease name
        disease_classes = ['Black Rot', 'Leaf Blight', 'ESCA', 'Healthy']
        predicted_disease = disease_classes[disease_index]
        
        # Get recommendations for the predicted disease
        disease_recommendations = get_disease_recommendations(predicted_disease)
        
        result = {
            "predicted_disease": predicted_disease,
            "confidence": float(prediction[0][disease_index]),
            "recommendations": disease_recommendations
        }
        
        return jsonify(result)
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        return jsonify({
            "error": f"Prediction Error: {str(e)}",
            "details": error_details
        }), 500

def get_farming_recommendations(weather_data):
    """Generate farming recommendations based on weather data"""
    recommendations = {}
    
    # Extract relevant weather data
    temp = weather_data['main']['temp']
    humidity = weather_data['main']['humidity']
    wind_speed = weather_data['wind']['speed']
    weather_condition = weather_data['weather'][0]['main'].lower()
    
    # Temperature based recommendations
    if temp > 30:
        recommendations["irrigation"] = "Increase irrigation by 20%. Water early morning or late evening to reduce evaporation."
        recommendations["crop_stress"] = "High temperature stress likely for crops. Consider shade cloth for sensitive plants."
    elif temp > 25:
        recommendations["irrigation"] = "Maintain regular irrigation schedule. Monitor soil moisture closely."
    elif temp < 5:
        recommendations["frost_protection"] = "Risk of frost damage. Cover sensitive crops and consider using frost protection methods."
    elif temp < 10:
        recommendations["planting"] = "Cool conditions may slow germination. Delay planting heat-loving crops."
    
    # Humidity based recommendations
    if humidity > 80:
        recommendations["disease_risk"] = "High risk of fungal diseases due to high humidity. Monitor crops closely."
        recommendations["spraying"] = "Consider preventative fungicide application if appropriate for your farming system."
    elif humidity < 30:
        recommendations["irrigation"] = "Low humidity may increase water loss. Consider increasing irrigation frequency."
    
    # Wind based recommendations
    if wind_speed > 10:
        recommendations["protection"] = "Strong winds can damage crops. Consider temporary windbreaks for vulnerable plants."
    
    # Weather condition based recommendations
    if "rain" in weather_condition:
        recommendations["field_work"] = "Postpone field operations that require dry conditions."
        recommendations["soil_erosion"] = "Monitor fields for potential erosion. Ensure proper drainage."
    elif "clear" in weather_condition or "sun" in weather_condition:
        recommendations["irrigation"] = "Check soil moisture levels as evaporation rates will be higher."
    
    return recommendations

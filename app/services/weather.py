"""OpenWeather API calls."""
import requests

from app.config import Config

# OpenWeather API - Fetch weather data based on location
def get_weather_data(city):
    """Fetch weather data from OpenWeather API using city name"""
    API_KEY = Config.OPENWEATHER_API_KEY
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&units=metric&appid={API_KEY}"
    
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        return None

# OpenWeather API - Fetch weather data based on coordinates
def get_weather_data_by_coords(lat, lon):
    """Fetch weather data from OpenWeather API using coordinates"""
    API_KEY = Config.OPENWEATHER_API_KEY
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&units=metric&appid={API_KEY}"
    
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        return None


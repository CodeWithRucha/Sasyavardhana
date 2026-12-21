"""Google Gemini API calls."""
import json

import requests

from app.config import Config


def gemini_url():
    """REST endpoint for the configured Gemini model."""
    return (f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}")


# Function to generate gemini-based recommendation (placeholder)
def get_gemini_recommendation(grape_variety, location, query):
    """Get detailed recommendations for grape varieties using Google's Gemini API"""
    # Gemini API configuration
    url = gemini_url()
    
    # Construct a comprehensive prompt that includes grape variety, location, and specific query
    prompt = f"""
    Provide detailed information about the grape variety '{grape_variety}' grown in {location}.
    
    Include:
    1. Specific climate requirements and adaptability for this variety
    2. Future climate predictions for growing this variety considering climate change
    3. Common diseases and pests that affect this variety, especially in {location}
    4. Detailed preventive measures for these diseases and pests
    5. Best practices for irrigation, fertilization, and vineyard management
    6. Specific advice related to: {query}
    
    Format the response in a well-structured way with clear sections.
    """
    
    # Request payload
    payload = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }],
        "generationConfig": {
            "temperature": 0.7,
            "topK": 40,
            "topP": 0.95,
            "maxOutputTokens": 800
        }
    }
    
    # Make API request
    try:
        response = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload)
        )
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Extract the generated text from the response
            if "candidates" in response_data and len(response_data["candidates"]) > 0:
                if "content" in response_data["candidates"][0]:
                    content = response_data["candidates"][0]["content"]
                    if "parts" in content and len(content["parts"]) > 0:
                        return content["parts"][0]["text"]
            
            return f"Could not get detailed information about {grape_variety} from Gemini API. Please try again later."
        else:
            # Fallback to basic information if API call fails
            return _get_fallback_recommendation(grape_variety, location, query)
    
    except Exception as e:
        # If any error occurs, use the fallback function
        return _get_fallback_recommendation(grape_variety, location, query)

def _get_fallback_recommendation(grape_variety, location, query):
    """Fallback function for when the Gemini API call fails"""
    # Basic recommendations based on grape variety
    recommendations = {
        "Thompson Seedless": "Thompson Seedless grapes thrive in warm, dry climates with well-drained soil. Focus on proper trellis training and regular pruning to maximize yields. As climate changes, consider increased water management and shade protection during extreme heat periods. Common pests include powdery mildew and spider mites - regular monitoring and preventive spraying with copper-based fungicides are recommended.",
        "Flame Seedless": "Flame Seedless requires consistent sunlight and warm temperatures. Pay special attention to irrigation during fruit development. With warming climates, ensure proper canopy management to protect fruits from sunburn. Disease prevention should focus on downy mildew and phylloxera control through cultural practices and resistant rootstocks.",
        "Crimson Seedless": "Crimson Seedless benefits from moderate temperatures and regular thinning to produce large, high-quality clusters. Future climate conditions may require earlier harvesting dates. Monitor closely for pierce's disease and leafroll virus, especially in warmer regions. Preventative measures include vector control and virus-tested planting material.",
        "Concord": "Concord grapes are disease-resistant but require cold winters for proper dormancy. Focus on balanced pruning and good air circulation. Climate change may affect winter chill hours - consider planting on north-facing slopes in warmer regions. Black rot and anthracnose can be issues - maintain clean vineyards and apply protective sprays before rain events.",
        "Moon Drops": "Moon Drops grapes need support for their elongated fruits. Ensure proper trellis systems and cluster thinning for best results. This variety may face challenges with irregular ripening in fluctuating future climates. Preventive measures should include proper canopy management and regulated deficit irrigation during certain growth stages.",
        "Black Corinth": "Black Corinth (Zante Currant) grapes need hot, dry conditions and produce small berries often used for drying. Climate warming may actually benefit this heat-loving variety, but increased pest pressure is likely. Implement robust IPM strategies focusing on early detection and biological controls where possible.",
        "Red Globe": "Red Globe produces large berries that require significant thinning and cluster management for best quality. This variety is particularly susceptible to extreme weather fluctuations expected with climate change. Preventive strategies should include windbreaks, shade cloth during heat waves, and excellent drainage systems to manage heavy rainfall events.",
        "Autumn Royal": "Autumn Royal benefits from extended growing seasons. Maintain adequate potassium levels for proper fruit coloration. Future climate projections indicate potential for earlier bud break, requiring frost protection systems. Focus on preventing bunch rot through proper canopy management and timely fungicide applications in humid conditions.",
        "Sultana": "Sultana (Thompson Seedless) grapes for raisin production need hot, dry conditions during ripening and harvest. Climate change may increase drought stress - implement water-efficient irrigation systems. Powdery mildew is a major concern; maintain good air circulation and apply preventive fungicides during susceptible growth stages."
    }
    
    base_response = recommendations.get(grape_variety, f"The {grape_variety} variety thrives with proper irrigation, good sunlight exposure, and regular monitoring for pests and diseases. In changing climate conditions, consider implementing water conservation techniques and heat mitigation strategies. Regular scouting for pests and preventive spraying are essential practices.")
    
    # Append some location-specific info
    if "rainfall" in query.lower() or "rain" in query.lower():
        return f"{base_response} In {location}, ensure proper drainage during rainy periods to prevent root diseases. Consider cover crops on vineyard floors to prevent erosion during heavy rainfall events."
    elif "pest" in query.lower() or "disease" in query.lower():
        return f"{base_response} Common pests in {location} include powdery mildew, downy mildew, and grape leafhoppers. Preventive measures include proper vineyard sanitation, maintaining open canopies for air circulation, and strategic application of appropriate fungicides and insecticides according to local IPM guidelines."
    elif "climate" in query.lower() or "future" in query.lower():
        return f"{base_response} Climate projections for {location} suggest increasing temperatures and more variable precipitation patterns. Consider row orientation to minimize afternoon sun exposure, install efficient irrigation systems, and select clones that tolerate heat stress. Diversifying grape varieties across your vineyard can also reduce climate-related risks."
    else:
        return base_response 
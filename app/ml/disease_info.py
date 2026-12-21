"""Disease labels and advice shown with predictions."""

# Class labels for grape diseases
class_names = ['Black Rot', 'Leaf Blight', 'Healthy', 'ESCA']
class_namesgrape = {
    1: "Healthy",  # Swapped from 0
    0: "Blotch Apple",  # Swapped from 1
    2: "Rotten Apple",
    3: "Scab Apple"
}

# Disease Information Dictionary
disease_info = {
    'Black Rot': {
        'symptoms': [
            'Circular brown lesions on leaves',
            'Dark sunken spots on fruit',
            'Fruit shriveling and drying on vines'
        ],
        'pesticides': ['Mancozeb', 'Myclobutanil', 'Captan','Copper Oxychloride'],
        'prevention': ['Prune infected parts', 'Ensure good air circulation']
    },
    'Leaf Blight': {
        'symptoms': ['Yellowish-brown spots on leaves', 'Leaf curling'],
        'pesticides': ['Streptomycin Sulfate', 'Copper Oxychloride','Ranman 400SC'],
        'prevention': ['Remove fallen leaves', 'Use resistant varieties']
    },
    'Healthy': {
        'symptoms': ['Lush green leaves', 'Healthy fruit production'],
        'pesticides': ['Neem Oil Spray', 'Sulfur Dust'],
        'prevention': ['Optimal watering', 'Regular plant inspection']
    },
    'ESCA': {
        'symptoms': ['Wood discoloration', 'Sudden wilting'],
        'pesticides': ['Fluazinam', 'Carbendazim','Manzate'],
        'prevention': ['Avoid wounding vines', 'Proper irrigation techniques']
    }
}


def get_disease_recommendations(disease):
    """Generate recommendations based on the predicted grape disease"""
    recommendations = {
        "Black Rot": [
            "Remove infected leaves and fruit to reduce spread",
            "Apply fungicides containing captan or myclobutanil",
            "Ensure proper air circulation by pruning",
            "Avoid overhead irrigation"
        ],
        "Leaf Blight": [
            "Apply copper-based fungicides as preventative measure",
            "Improve air circulation in the vineyard",
            "Remove infected plant material promptly",
            "Avoid wetting leaves during irrigation"
        ],
        "ESCA": [
            "Apply sulfur or potassium bicarbonate-based fungicides",
            "Increase sunlight exposure through proper pruning",
            "Maintain good air circulation in the vineyard",
            "Monitor humidity levels and ventilate as needed"
        ],
        "Healthy": [
            "Continue regular monitoring",
            "Maintain balanced fertilization",
            "Implement preventative measures based on weather conditions",
            "Follow recommended vineyard management practices"
        ]
    }
    
    return recommendations.get(disease, ["No specific recommendations available for this condition"])

"""Farm planning: farming timeline, vineyard layout and seasonal activities."""
import calendar
import math
from datetime import datetime, timedelta

# Function to generate a farming timeline based on grape variety and planting date
def generate_farming_timeline(grape_variety, planting_date, location=None):
    """Generate a comprehensive farming timeline based on grape variety and planting date"""
    # Convert planting_date string to datetime object if needed
    if isinstance(planting_date, str):
        planting_date = datetime.strptime(planting_date, "%Y-%m-%d")
    
    # Basic structure for a farming timeline
    timeline = []
    task_id = 0
    
    # Year 1 timeline
    # Pre-planting and planting phase (Month 0-1)
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Soil Testing",
        "description": "Conduct soil pH test, check nutrient levels",
        "category": "preparation",
        "start_date": (planting_date - timedelta(days=14)).strftime("%Y-%m-%d"),
        "due_date": (planting_date - timedelta(days=10)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Land Preparation",
        "description": "Deep plowing, leveling, and adding organic matter",
        "category": "preparation",
        "start_date": (planting_date - timedelta(days=10)).strftime("%Y-%m-%d"),
        "due_date": (planting_date - timedelta(days=3)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Install Irrigation System",
        "description": "Set up drip irrigation system for water efficiency",
        "category": "preparation",
        "start_date": (planting_date - timedelta(days=7)).strftime("%Y-%m-%d"),
        "due_date": (planting_date - timedelta(days=1)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Planting Day",
        "description": f"Plant {grape_variety} vines with proper spacing",
        "category": "planting",
        "start_date": planting_date.strftime("%Y-%m-%d"),
        "due_date": planting_date.strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    # Early Establishment Phase (Months 1-3)
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Deep Watering",
        "description": "Provide 10-15 liters per plant",
        "category": "water",
        "start_date": planting_date.strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=1)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Apply Mulch",
        "description": "Apply organic mulch around plants to retain moisture",
        "category": "soil",
        "start_date": (planting_date + timedelta(days=1)).strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=3)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Regular Watering",
        "description": "Water every 3-4 days (5-10 liters per vine)",
        "category": "water",
        "start_date": (planting_date + timedelta(days=3)).strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=30)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "First Fertilization",
        "description": "Apply NPK 10-10-10 (half dose)",
        "category": "fertilize",
        "start_date": (planting_date + timedelta(days=10)).strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=10)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    # Support Setup Phase (Months 3-4)
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Install Trellis System",
        "description": "Set up wooden posts with wires for vine training",
        "category": "structure",
        "start_date": (planting_date + timedelta(days=30)).strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=45)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Shoot Training",
        "description": "Train primary shoots onto trellis",
        "category": "training",
        "start_date": (planting_date + timedelta(days=45)).strftime("%Y-%m-%d"),
        "due_date": (planting_date + timedelta(days=60)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    # First Year Growth Management (Months 4-12)
    for month in range(4, 13):
        # Adjust water frequency based on season
        if 6 <= month <= 9:  # Summer/Monsoon
            water_days = "7-10"
            water_amount = "10-12"
        else:  # Other seasons
            water_days = "10-14"
            water_amount = "8-10"
            
        timeline.append({
            "id": str(task_id := task_id + 1),
            "title": f"Month {month} Watering",
            "description": f"Water every {water_days} days ({water_amount} liters per vine)",
            "category": "water",
            "start_date": (planting_date + timedelta(days=30*(month-1))).strftime("%Y-%m-%d"),
            "due_date": (planting_date + timedelta(days=30*month)).strftime("%Y-%m-%d"),
            "status": "pending"
        })
        
        # Seasonal pruning and fertilization
        if month == 6:  # Early summer pruning
            timeline.append({
                "id": str(task_id := task_id + 1),
                "title": "First Summer Pruning",
                "description": "Remove extra shoots, keeping only 2-3 strongest",
                "category": "prune",
                "start_date": (planting_date + timedelta(days=30*5 + 15)).strftime("%Y-%m-%d"),
                "due_date": (planting_date + timedelta(days=30*5 + 20)).strftime("%Y-%m-%d"),
                "status": "pending"
            })
        
        if month == 7:  # Mid-summer fertilization
            timeline.append({
                "id": str(task_id := task_id + 1),
                "title": "Summer Fertilization",
                "description": "Apply NPK 10-10-10 (full dose) + micronutrients",
                "category": "fertilize",
                "start_date": (planting_date + timedelta(days=30*6 + 10)).strftime("%Y-%m-%d"),
                "due_date": (planting_date + timedelta(days=30*6 + 15)).strftime("%Y-%m-%d"),
                "status": "pending"
            })
            
        if month == 8:  # Pest control in monsoon
            timeline.append({
                "id": str(task_id := task_id + 1),
                "title": "Pest Control",
                "description": "Spray neem oil or organic insecticides",
                "category": "pest",
                "start_date": (planting_date + timedelta(days=30*7 + 5)).strftime("%Y-%m-%d"),
                "due_date": (planting_date + timedelta(days=30*7 + 10)).strftime("%Y-%m-%d"),
                "status": "pending"
            })
            
        if month == 11:  # Winter pruning
            timeline.append({
                "id": str(task_id := task_id + 1),
                "title": "Winter Pruning",
                "description": "Prune back vines to shape for next year",
                "category": "prune",
                "start_date": (planting_date + timedelta(days=30*10 + 10)).strftime("%Y-%m-%d"),
                "due_date": (planting_date + timedelta(days=30*10 + 15)).strftime("%Y-%m-%d"),
                "status": "pending"
            })
            
            timeline.append({
                "id": str(task_id := task_id + 1),
                "title": "Winter Fertilization",
                "description": "Apply potassium-based fertilizer for winter hardiness",
                "category": "fertilize",
                "start_date": (planting_date + timedelta(days=30*10 + 20)).strftime("%Y-%m-%d"),
                "due_date": (planting_date + timedelta(days=30*10 + 25)).strftime("%Y-%m-%d"),
                "status": "pending"
            })
    
    # Year 2 Timeline (key events only)
    year2_start = planting_date.replace(year=planting_date.year + 1)
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 2 - Winter Pruning",
        "description": "Remove weak and overcrowded branches",
        "category": "prune",
        "start_date": (year2_start + timedelta(days=15)).strftime("%Y-%m-%d"),
        "due_date": (year2_start + timedelta(days=20)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 2 - Spring Fertilization",
        "description": "Apply NPK 15-15-15 + organic manure",
        "category": "fertilize",
        "start_date": (year2_start + timedelta(days=30)).strftime("%Y-%m-%d"),
        "due_date": (year2_start + timedelta(days=35)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 2 - Flowering Stage",
        "description": "Monitor flower buds appearance",
        "category": "monitor",
        "start_date": (year2_start + timedelta(days=100)).strftime("%Y-%m-%d"),
        "due_date": (year2_start + timedelta(days=120)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 2 - Fruit Set",
        "description": "Apply Calcium & Magnesium fertilizers",
        "category": "fertilize",
        "start_date": (year2_start + timedelta(days=150)).strftime("%Y-%m-%d"),
        "due_date": (year2_start + timedelta(days=155)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 2 - First Small Harvest",
        "description": f"Harvest small amount of {grape_variety} grapes",
        "category": "harvest",
        "start_date": (year2_start + timedelta(days=240)).strftime("%Y-%m-%d"),
        "due_date": (year2_start + timedelta(days=260)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    # Year 3-4 Full Production (key milestones)
    year3_start = planting_date.replace(year=planting_date.year + 2)
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 3 - Full Production Preparation",
        "description": "Ensure trellis system can support full yield",
        "category": "structure",
        "start_date": (year3_start + timedelta(days=30)).strftime("%Y-%m-%d"),
        "due_date": (year3_start + timedelta(days=45)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    timeline.append({
        "id": str(task_id := task_id + 1),
        "title": "Year 3 - First Full Harvest",
        "description": f"Harvest mature {grape_variety} grapes (15-20 kg per vine)",
        "category": "harvest",
        "start_date": (year3_start + timedelta(days=240)).strftime("%Y-%m-%d"),
        "due_date": (year3_start + timedelta(days=260)).strftime("%Y-%m-%d"),
        "status": "pending"
    })
    
    # Return the complete timeline
    return timeline

# Function to calculate optimal farm layout
def calculate_farm_layout(farm_length, farm_width, plant_length_spacing, plant_width_spacing):
    """Calculate optimal farm layout for grape cultivation"""
    # Calculate maximum plants that can be accommodated
    max_plants_width = math.floor(farm_width / plant_width_spacing)
    max_plants_length = math.floor(farm_length / plant_length_spacing)
    max_capacity = max_plants_width * max_plants_length
    
    # Calculate used area
    used_width = max_plants_width * plant_width_spacing
    used_length = max_plants_length * plant_length_spacing
    used_area = used_width * used_length
    total_area = farm_width * farm_length
    utilization = (used_area / total_area) * 100
    
    return {
        "max_plants_width": max_plants_width,
        "max_plants_length": max_plants_length,
        "max_capacity": max_capacity,
        "used_width": used_width,
        "used_length": used_length,
        "used_area": used_area,
        "total_area": total_area,
        "utilization": utilization
    }

# Function to get seasonal activities based on date
def get_seasonal_activities(date):
    month = date.month
    day = date.day
    current_month_name = calendar.month_name[month]
    
    # Define activities for each period
    activities = {
        # Land Preparation & Planting (April – June)
        4: {
            'phase': 'Land Preparation & Planting',
            'current': [
                'Deep plowing, leveling, and soil testing (April 1-15)' if day <= 15 else 'Apply organic manure and fertilizers (April 16-30)',
            ],
            'upcoming': [
                'Install drip irrigation and trellis system (May 1-15)',
                'Plant grape saplings at spacing (May 16-31)',
                'Provide shade nets to protect young plants (June)'
            ]
        },
        5: {
            'phase': 'Land Preparation & Planting',
            'current': [
                'Install drip irrigation and trellis system (May 1-15)' if day <= 15 else 'Plant grape saplings at spacing (May 16-31)',
            ],
            'upcoming': [
                'Provide shade nets to protect young plants (June)',
                'First training of vines on trellis/wires (July)',
                'Apply nitrogen-rich fertilizers (July)'
            ]
        },
        6: {
            'phase': 'Land Preparation & Planting',
            'current': [
                'Provide shade nets to protect young plants from excess rain',
            ],
            'upcoming': [
                'First training of vines on trellis/wires (July)',
                'Apply nitrogen-rich fertilizers (July)',
                'Spray bio-pesticides to control mealybugs (July)'
            ]
        },
        
        # Vine Growth & Canopy Development (July – September)
        7: {
            'phase': 'Vine Growth & Canopy Development',
            'current': [
                'First training of vines on trellis/wires',
                'Apply nitrogen-rich fertilizers (Urea, Ammonium Sulfate)',
                'Spray bio-pesticides to control mealybugs'
            ],
            'upcoming': [
                'Remove weak or unwanted shoots (August)',
                'First pruning (back pruning) to encourage strong growth (August)',
                'Second pruning to prepare for flowering (September)'
            ]
        },
        8: {
            'phase': 'Vine Growth & Canopy Development',
            'current': [
                'Remove weak or unwanted shoots (canopy management)',
                'First pruning (back pruning) to encourage strong shoot growth'
            ],
            'upcoming': [
                'Second pruning to prepare for flowering (September)',
                'Spray Gibberellic Acid to induce flowering (September)',
                'Regular irrigation for uniform flowering (October)'
            ]
        },
        9: {
            'phase': 'Vine Growth & Canopy Development',
            'current': [
                'Second pruning (forward pruning) to prepare for flowering',
                'Spray Gibberellic Acid (GA3) to induce flowering'
            ],
            'upcoming': [
                'Regular irrigation for uniform flowering (October)',
                'Apply Phosphorous and Potassium fertilizers (October)',
                'Protect from thrips, mites, and downy mildew (October)'
            ]
        },
        
        # Flowering & Fruit Setting (October – December)
        10: {
            'phase': 'Flowering & Fruit Setting',
            'current': [
                'Regular irrigation for uniform flowering',
                'Apply Phosphorous and Potassium fertilizers to strengthen flowers',
                'Protect from thrips, mites, and downy mildew'
            ],
            'upcoming': [
                'Monitor and remove excess flower clusters (November)',
                'Apply Calcium Nitrate and Boron for fruit setting (November)',
                'Ensure pollination-friendly environment (December)'
            ]
        },
        11: {
            'phase': 'Flowering & Fruit Setting',
            'current': [
                'Monitor and remove excess flower clusters (only 2-3 per shoot)',
                'Apply Calcium Nitrate and Boron for fruit setting'
            ],
            'upcoming': [
                'Ensure pollination-friendly environment (December)',
                'Apply Sulfur & Copper sprays to prevent fungal diseases (December)',
                'First fruit thinning to remove weak berries (January)'
            ]
        },
        12: {
            'phase': 'Flowering & Fruit Setting',
            'current': [
                'Fruit set stage begins; ensure pollination-friendly environment',
                'Apply Sulfur & Copper sprays to prevent fungal diseases'
            ],
            'upcoming': [
                'First fruit thinning to remove weak berries (January)',
                'Apply Potassium Nitrate for better berry size (January)',
                'Use Gibberellic Acid spray for berry elongation (January)'
            ]
        },
        
        # Berry Growth & Development (January – March)
        1: {
            'phase': 'Berry Growth & Development',
            'current': [
                'First fruit thinning to remove weak berries',
                'Apply Potassium Nitrate (KNO₃) for better berry size',
                'Use Gibberellic Acid (GA3) spray for berry elongation'
            ],
            'upcoming': [
                'Bunch thinning to maintain fruit uniformity (February)',
                'Reduce nitrogen fertilizers, increase Potassium & Calcium (February)',
                'Stop heavy irrigation to prevent cracking (March)'
            ]
        },
        2: {
            'phase': 'Berry Growth & Development',
            'current': [
                'Bunch thinning to maintain fruit uniformity',
                'Reduce nitrogen fertilizers and increase Potassium & Calcium sprays',
                'Reduce irrigation before harvesting to improve sweetness'
            ],
            'upcoming': [
                'Final monitoring of diseases and fruit quality (March)',
                'Stop heavy irrigation to prevent cracking (March)',
                'First harvest for early varieties (March)'
            ]
        },
        3: {
            'phase': 'Berry Growth & Development / Harvesting',
            'current': [
                'Final monitoring of diseases and fruit quality',
                'Stop heavy irrigation to prevent cracking',
                'First harvest for early varieties' if day >= 15 else 'Prepare for harvesting'
            ],
            'upcoming': [
                'Handpick grapes early in the morning (March 15 - April 10)',
                'Remove damaged bunches during harvest',
                'Sulfur fumigation to prevent fungal growth'
            ] if day < 15 else [
                'Sorting based on size, color, and variety (April 11-30)',
                'Pack in ventilated boxes (April 11-30)',
                'Transport to local mandis (April 20-May 10)'
            ]
        }
    }
    
    # If no activities defined for this month, return general info
    if month not in activities:
        return {
            'phase': 'Maintenance Phase',
            'current': [
                'Routine check for pest or disease',
                'Standard irrigation based on soil moisture',
                'Regular monitoring of vine growth'
            ],
            'upcoming': [
                'Prepare for next seasonal activity',
                'Plan fertilizer application based on soil test',
                'Maintain trellis and support system'
            ]
        }
    
    return activities[month]


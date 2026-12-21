"""Farmer dashboard: farms, schedules, plant notes, alerts, weather insights and PDF export."""
import json
import os
from datetime import datetime, timedelta

import requests
from bson.objectid import ObjectId
from flask import Blueprint, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from app.config import Config
from app.db.farm_planner import (
    assign_consultant_to_farmer, create_alert, create_farm, create_plant_note, create_schedule, db, delete_alert,
    delete_farm, delete_plant_note, get_alerts_by_user, get_all_consultants, get_comments_by_farm, get_consultant_by_id,
    get_farm_by_id, get_farms_by_user, get_latest_weather, get_plant_note, get_plant_notes_by_farm,
    get_schedule_by_farm_id, get_user_by_id, grape_varieties_collection, mark_alert_as_read, save_weather_data,
    update_plant_note, update_task_status,
)
from app.services.farm_planning import calculate_farm_layout, generate_farming_timeline, get_seasonal_activities
from app.services.gemini import get_gemini_recommendation, gemini_url
from app.services.pdf_report import generate_pdf_plan
from app.services.weather import get_weather_data, get_weather_data_by_coords

bp = Blueprint("farm", __name__)


@bp.route('/dashboard')
def dashboard():
    # Check if user is logged in
    if 'user_id' not in session:
        flash('Please log in to access your dashboard', 'error')
        return redirect(url_for('auth.login'))
    
    # Get user info
    user = get_user_by_id(session['user_id'])
    if not user:
        session.pop('user_id', None)
        flash('User not found. Please log in again.', 'error')
        return redirect(url_for('auth.login'))
    
    # Get user's farms
    farms = get_farms_by_user(session['user_id'])
    
    # Get latest weather data
    weather = get_latest_weather(user['location'])
    
    # Get alerts
    alerts = get_alerts_by_user(session['user_id'])
    
    # Get current seasonal activities
    activities = get_seasonal_activities(datetime.now())
    
    return render_template(
        'farm/dashboard.html',
        user=user,
        farms=farms,
        weather=weather,
        alerts=alerts,
        activities=activities
    )

@bp.route('/farm/new', methods=['GET', 'POST'])
def new_farm():
    if 'user_id' not in session:
        flash('Please log in to create a farm', 'error')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        # Get form data
        farm_name = request.form.get('farm_name')
        farm_length = float(request.form.get('farm_length'))
        farm_width = float(request.form.get('farm_width'))
        grape_variety = request.form.get('grape_variety')
        plant_width_spacing = float(request.form.get('plant_width_spacing', 1.8))
        plant_length_spacing = float(request.form.get('plant_length_spacing', 2.4))
        
        # Create plant spacing object
        plant_spacing = {
            "width": plant_width_spacing,
            "length": plant_length_spacing
        }
        
        # Create new farm
        farm_id = create_farm(
            session['user_id'],
            farm_name,
            farm_length,
            farm_width, 
            grape_variety,
            plant_spacing
        )
        
        if farm_id:
            flash('Farm created successfully!', 'success')
            return redirect(url_for('farm.farm_details', farm_id=farm_id))
        else:
            flash('Error creating farm. Please try again.', 'error')
    
    # Get grape varieties for dropdown
    grape_varieties = list(grape_varieties_collection.find({}, {"name": 1, "recommended_spacing": 1}))
    
    return render_template('farm/new_farm.html', grape_varieties=grape_varieties)

@bp.route('/farm/<farm_id>')
def farm_details(farm_id):
    if 'user_id' not in session:
        flash('Please log in to view farm details', 'error')
        return redirect(url_for('auth.login'))
    
    # Get farm details
    farm = get_farm_by_id(farm_id)
    if not farm:
        flash('Farm not found', 'error')
        return redirect(url_for('farm.dashboard'))
    
    # Check if user owns this farm
    if str(farm['user_id']) != session['user_id']:
        flash('Access denied: You do not own this farm', 'error')
        return redirect(url_for('farm.dashboard'))
    
    # Get farm schedule
    schedule = get_schedule_by_farm_id(farm_id)
    
    # Get layout data
    layout = calculate_farm_layout(
        farm['length'], 
        farm['width'], 
        farm['plant_spacing']['length'], 
        farm['plant_spacing']['width']
    )
    
    # Get comments from consultants
    comments = get_comments_by_farm(farm_id)
    
    # Get user details to check if consultant is assigned
    user = get_user_by_id(session['user_id'])
    consultant_name = None
    
    if user and 'consultant_id' in user and user['consultant_id']:
        consultant = get_consultant_by_id(user['consultant_id'])
        if consultant:
            consultant_name = consultant['name']
    
    return render_template(
        'farm/farm_details.html',
        farm=farm,
        schedule=schedule,
        layout=layout,
        comments=comments,
        user=user,
        consultant_name=consultant_name
    )

@bp.route('/farm/<farm_id>/schedule', methods=['GET', 'POST'])
def farm_schedule(farm_id):
    if 'user_id' not in session:
        flash('Please log in to access farm schedule', 'error')
        return redirect(url_for('auth.login'))
    
    # Get farm details
    farm = get_farm_by_id(farm_id)
    if not farm:
        flash('Farm not found', 'error')
        return redirect(url_for('farm.dashboard'))
    
    # Check if user owns this farm
    if str(farm['user_id']) != session['user_id']:
        flash('Access denied: You do not own this farm', 'error')
        return redirect(url_for('farm.dashboard'))
    
    if request.method == 'POST':
        # Get planting date
        planting_date = request.form.get('planting_date')
        try:
            planting_date = datetime.strptime(planting_date, '%Y-%m-%d')
        except ValueError:
            flash('Invalid date format. Please use YYYY-MM-DD.', 'error')
            return redirect(url_for('farm.farm_schedule', farm_id=farm_id))
        
        # Generate farming timeline
        tasks = generate_farming_timeline(farm['grape_variety'], planting_date)
        
        # Set end date to 3 years after planting date
        end_date = planting_date.replace(year=planting_date.year + 3)
        
        # Create or update schedule
        existing_schedule = get_schedule_by_farm_id(farm_id)
        
        if existing_schedule:
            from bson.objectid import ObjectId
            from app.db.farm_planner import schedules_collection
            
            schedules_collection.update_one(
                {"_id": ObjectId(existing_schedule['_id'])},
                {
                    "$set": {
                        "planting_date": planting_date,
                        "end_date": end_date,
                        "tasks": tasks,
                        "updated_at": datetime.now()
                    }
                }
            )
            
            schedule_id = str(existing_schedule['_id'])
            flash('Schedule updated successfully!', 'success')
        else:
            schedule_id = create_schedule(farm_id, planting_date, tasks, end_date)
            flash('Schedule created successfully!', 'success')
        
        # Create alert for upcoming tasks
        upcoming_tasks = [task for task in tasks if datetime.strptime(task['start_date'], '%Y-%m-%d') <= datetime.now() + timedelta(days=7)]
        
        for task in upcoming_tasks[:3]:  # Limit to 3 alerts
            create_alert(
                session['user_id'],
                farm_id,
                f"Upcoming task: {task['title']} - {task['description']}",
                "task",
                datetime.strptime(task['due_date'], '%Y-%m-%d')
            )
        
        return redirect(url_for('farm.farm_details', farm_id=farm_id))
    
    # Get current schedule if exists
    schedule = get_schedule_by_farm_id(farm_id)
    
    return render_template(
        'farm/farm_schedule.html',
        farm=farm,
        schedule=schedule
    )


@bp.route('/api/task/<schedule_id>/<task_id>', methods=['PUT'])
def update_task(schedule_id, task_id):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    # Get data from request
    data = request.get_json()
    status = data.get('status')
    
    if not status:
        return jsonify({"error": "Status is required"}), 400
    
    # Update task status
    success = update_task_status(schedule_id, task_id, status)
    
    if success:
        # Get the task details and farm details
        from app.db.farm_planner import schedules_collection
        from bson.objectid import ObjectId
        
        schedule = schedules_collection.find_one({"_id": ObjectId(schedule_id)})
        if schedule:
            farm_id = schedule.get('farm_id')
            farm = get_farm_by_id(farm_id)
            task = None
            
            # Find the task in the schedule
            for t in schedule.get('tasks', []):
                if t.get('id') == task_id:
                    task = t
                    break
            
            if task and farm:
                # Create notification for completed task
                if status == 'completed':
                    create_alert(
                        session['user_id'],
                        farm_id,
                        f"Task completed: {task.get('title')} for {farm.get('farm_name')}",
                        "task_completed",
                        datetime.now()
                    )
                # Create reminder notification if task is due soon and status is pending
                elif status == 'pending' and 'due_date' in task:
                    due_date = datetime.strptime(task.get('due_date'), '%Y-%m-%d')
                    if due_date - datetime.now() <= timedelta(days=3):
                        create_alert(
                            session['user_id'],
                            farm_id,
                            f"Upcoming task reminder: {task.get('title')} for {farm.get('farm_name')} due on {task.get('due_date')}",
                            "task_reminder",
                            due_date
                        )
        
        return jsonify({"success": True}), 200
    else:
        return jsonify({"error": "Failed to update task"}), 500
    

@bp.route('/api/pending-tasks')
def get_pending_tasks():
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    # Get user's farms
    farms = get_farms_by_user(session['user_id'])
    
    pending_tasks = []
    for farm in farms:
        schedule = get_schedule_by_farm_id(str(farm['_id']))
        if schedule and 'tasks' in schedule:
            for task in schedule['tasks']:
                if task.get('status') == 'pending':
                    # Add task details and farm name
                    task_data = {
                        'task_id': task.get('id'),
                        'schedule_id': str(schedule['_id']),
                        'farm_id': str(farm['_id']),
                        'farm_name': farm.get('farm_name'),
                        'title': task.get('title'),
                        'description': task.get('description'),
                        'start_date': task.get('start_date'),
                        'due_date': task.get('due_date'),
                        'category': task.get('category')
                    }
                    pending_tasks.append(task_data)
    
    return jsonify({"tasks": pending_tasks}), 200

@bp.route('/api/farm/layout', methods=['POST'])
def calculate_layout():
    # Get form data
    data = request.get_json()
    farm_width = float(data.get('farmWidth', 0))
    farm_length = float(data.get('farmLength', 0))
    plant_width_spacing = float(data.get('plantWidthSpacing', 1.8))
    plant_length_spacing = float(data.get('plantLengthSpacing', 2.4))
    
    # Calculate layout
    layout = calculate_farm_layout(farm_length, farm_width, plant_length_spacing, plant_width_spacing)
    
    # Get current date and appropriate activities
    activities = get_seasonal_activities(datetime.now())
    
    return jsonify({
        "layout": layout,
        "activities": activities
    })

@bp.route('/api/weather/<location>')
def weather(location):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        # Get latest weather from database
        weather_data = get_latest_weather(location)
        
        # If weather data is older than 1 hour or doesn't exist, fetch new data
        if not weather_data or (datetime.now() - weather_data['timestamp']).total_seconds() > 3600:
            print(f"Fetching new weather data for location: {location}")
            new_weather_data = get_weather_data(location)
            if new_weather_data:
                save_weather_data(location, new_weather_data)
                return jsonify(new_weather_data)
            else:
                print(f"Failed to fetch weather data for location: {location}")
                return jsonify({"error": f"Failed to fetch weather data for {location}"}), 500
        
        if weather_data:
            return jsonify(weather_data['data'])
        else:
            return jsonify({"error": "Weather data not available"}), 500
    except Exception as e:
        print(f"Error in weather API: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@bp.route('/api/weather')
def weather_by_coords():
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        lat = request.args.get('lat')
        lon = request.args.get('lon')
        
        if not lat or not lon:
            return jsonify({"error": "Latitude and longitude are required"}), 400
        
        print(f"Fetching weather for coordinates: {lat}, {lon}")
        
        # Create a location key for database storage
        location_key = f"coords_{lat}_{lon}"
        
        # Get latest weather from database
        weather_data = get_latest_weather(location_key)
        
        # If weather data is older than 1 hour or doesn't exist, fetch new data
        if not weather_data or (datetime.now() - weather_data['timestamp']).total_seconds() > 3600:
            new_weather_data = get_weather_data_by_coords(lat, lon)
            if new_weather_data:
                print(f"Successfully fetched weather data for coordinates: {lat}, {lon}")
                # Update user's location in the database if reverse geocoding data is available
                if 'name' in new_weather_data:
                    user_id = session.get('user_id')
                    location_name = new_weather_data.get('name', '')
                    print(f"Updating user location to: {location_name}")
                    db.users.update_one(
                        {"_id": ObjectId(user_id)},
                        {"$set": {"location": location_name}}
                    )
                
                save_weather_data(location_key, new_weather_data)
                return jsonify(new_weather_data)
            else:
                print(f"Failed to fetch weather data for coordinates: {lat}, {lon}")
                return jsonify({"error": "Failed to fetch weather data for these coordinates"}), 500
        
        if weather_data:
            return jsonify(weather_data['data'])
        else:
            return jsonify({"error": "Weather data not available"}), 500
    except Exception as e:
        print(f"Error in weather by coords API: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@bp.route('/api/recommendations', methods=['POST'])
def get_recommendations():
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    grape_variety = data.get('grape_variety')
    location = data.get('location')
    query = data.get('query', '')
    
    # Get recommendations from Gemini API (or placeholder)
    recommendation = get_gemini_recommendation(grape_variety, location, query)
    
    return jsonify({
        "recommendation": recommendation
    })

@bp.route('/api/weather/insights', methods=['GET'])
def get_weather_insights():
    """Get farming insights based on current weather conditions using Gemini API"""
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        user = get_user_by_id(session['user_id'])
        location = user.get('location', 'unknown location')
        
        # Get latest weather data for this user's location
        weather_data = get_latest_weather(location)
        
        if not weather_data or not weather_data.get('data'):
            return jsonify({"error": "Weather data not available"}), 404
        
        # Extract key weather information
        weather = weather_data['data']
        current_temp = weather['main']['temp']
        humidity = weather['main']['humidity']
        weather_condition = weather['weather'][0]['main'] if weather.get('weather') and len(weather['weather']) > 0 else "Unknown"
        weather_description = weather['weather'][0]['description'] if weather.get('weather') and len(weather['weather']) > 0 else "Unknown"
        
        # Construct a targeted prompt for Gemini API
        farming_prompt = f"""
        Based on these current weather conditions in {location}:
        - Temperature: {current_temp}°C
        - Weather: {weather_condition} ({weather_description})
        - Humidity: {humidity}%
        
        Provide a very brief (maximum 50 words) specific farming advice for grape cultivation. 
        Focus on immediate actions farmers should take considering these exact weather conditions.
        Be specific and actionable.
        """
        
        # Get insights from Gemini API
        url = gemini_url()
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": farming_prompt
                }]
            }],
            "generationConfig": {
                "temperature": 0.7,
                "topK": 40,
                "topP": 0.95,
                "maxOutputTokens": 100
            }
        }
        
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
                        insight = content["parts"][0]["text"].strip()
                        return jsonify({"insight": insight})
        
        # Fallback responses based on weather conditions
        fallback_insights = {
            "Clear": "Clear skies are ideal for vineyard maintenance. Check for pests, ensure adequate sunlight exposure for all vines, and monitor moisture levels.",
            "Clouds": "Cloudy conditions reduce evaporation. Good time for light pruning and training. Monitor humidity levels to prevent fungal diseases.",
            "Rain": "Rainfall increases disease risk. Avoid walking in wet vineyards to prevent spreading pathogens. Check drainage systems and monitor for standing water.",
            "Drizzle": "Light moisture can benefit vines but watch for prolonged leaf wetness. Monitor for early signs of mildew or rot if humidity remains high.",
            "Thunderstorm": "After storms, check for physical damage to vines and trellises. Ensure proper drainage and watch for signs of disease over the next few days.",
            "Snow": "Protect vines from cold damage. Ensure drainage for melting snow and inspect for broken canes or trellis damage from snow weight.",
            "Mist": "Misty conditions increase disease pressure. Avoid unnecessary vineyard work and monitor for early signs of fungal infection.",
            "Fog": "Foggy conditions increase fungal disease risk. Delay spraying operations and minimize activity in the vineyard.",
            "Haze": "Reduced sunlight may slow ripening. Monitor vine health and consider adjusted harvest timing if conditions persist."
        }
        
        # Get a fallback insight based on the current weather condition
        fallback = fallback_insights.get(weather_condition, 
            "Monitor vineyard conditions closely. Adjust irrigation based on humidity and temperature. Check for signs of stress or disease.")
        
        return jsonify({"insight": fallback})
    
    except Exception as e:
        print(f"Error getting weather insights: {str(e)}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500
    


@bp.route('/api/export-pdf/<farm_id>')
def export_pdf(farm_id):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        # Get farm and schedule data
        farm = get_farm_by_id(farm_id)
        schedule = get_schedule_by_farm_id(farm_id)
        
        if not farm or not schedule:
            return jsonify({"error": "Farm or schedule not found"}), 404
        
        # Generate PDF using the updated function
        result = generate_pdf_plan(farm, schedule)
        
        if result['success']:
            return jsonify({
                "message": "PDF generated successfully", 
                "download_url": f"/download/pdf/{result['filename']}"
            })
        else:
            return jsonify({"error": result['message']}), 500
    
    except Exception as e:
        print(f"PDF generation error: {str(e)}")
        return jsonify({"error": f"Failed to generate PDF: {str(e)}"}), 500

@bp.route('/download/pdf/<filename>')
def download_pdf(filename):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        # Validate filename to prevent directory traversal attacks
        if '..' in filename or '/' in filename:
            return jsonify({"error": "Invalid filename"}), 400
        
        # Path to the PDF file
        pdf_dir = str(Config.PDF_FOLDER)
        
        if not os.path.exists(os.path.join(pdf_dir, filename)):
            return jsonify({"error": "PDF file not found"}), 404
            
        return send_from_directory(pdf_dir, filename, as_attachment=True)
    
    except Exception as e:
        print(f"PDF download error: {str(e)}")
        return jsonify({"error": f"Failed to download PDF: {str(e)}"}), 500
 


@bp.route('/api/alerts/<alert_id>/read', methods=['PUT'])
def read_alert(alert_id):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    success = mark_alert_as_read(alert_id)
    
    if success:
        return jsonify({"success": True}), 200
    else:
        return jsonify({"error": "Failed to mark alert as read"}), 500

@bp.route('/api/alerts/<alert_id>/delete', methods=['DELETE'])
def delete_alert_route(alert_id):
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    success = delete_alert(alert_id)
    
    if success:
        return jsonify({"success": True}), 200
    else:
        return jsonify({"error": "Failed to delete alert"}), 500
    

@bp.route('/notifications')
def notifications():
    # Check if user is logged in
    if 'user_id' not in session:
        flash('Please log in to access your notifications', 'error')
        return redirect(url_for('auth.login'))
    
    # Get user info
    user = get_user_by_id(session['user_id'])
    if not user:
        session.pop('user_id', None)
        flash('User not found. Please log in again.', 'error')
        return redirect(url_for('auth.login'))
    
    # Get all alerts for the user
    alerts = get_alerts_by_user(session['user_id'])
    
    return render_template(
        'farm/notifications.html',
        user=user,
        alerts=alerts
    )
@bp.route('/farm/<farm_id>/delete', methods=['POST'])
def delete_farm_route(farm_id):
    if 'user_id' not in session:
        flash('Please log in to delete a farm', 'error')
        return redirect(url_for('auth.login'))
    
    # Get farm details to check if user owns it
    farm = get_farm_by_id(farm_id)
    if not farm:
        flash('Farm not found', 'error')
        return redirect(url_for('farm.dashboard'))
    
    # Check if user owns this farm
    if str(farm['user_id']) != session['user_id']:
        flash('Access denied: You do not own this farm', 'error')
        return redirect(url_for('farm.dashboard'))
    
    # Delete the farm
    success = delete_farm(farm_id)
    
    if success:
        flash('Farm deleted successfully', 'success')
    else:
        flash('Error deleting farm', 'error')
    
    return redirect(url_for('farm.dashboard'))

# Plant Notes API endpoints
# Plant Notes API endpoints
@bp.route('/api/plant-notes/<farm_id>', methods=['GET'])
def get_plant_notes(farm_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required"}), 401
    
    # Check if user owns this farm
    farm = get_farm_by_id(farm_id)
    if not farm or str(farm['user_id']) != session['user_id']:
        return jsonify({"success": False, "error": "Access denied"}), 403
    
    notes = get_plant_notes_by_farm(farm_id)
    return jsonify({"success": True, "notes": notes})

@bp.route('/api/plant-notes/<farm_id>', methods=['POST'])
def create_plant_note_route(farm_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required"}), 401
    
    # Check if user owns this farm
    farm = get_farm_by_id(farm_id)
    if not farm or str(farm['user_id']) != session['user_id']:
        return jsonify({"success": False, "error": "Access denied"}), 403
    
    data = request.json
    
    # Validate required fields
    required_fields = ['row', 'col', 'title', 'type', 'content']
    for field in required_fields:
        if field not in data:
            return jsonify({"success": False, "error": f"Missing required field: {field}"}), 400
    
    # Create the note
    note = create_plant_note(
        farm_id=farm_id,
        row=data['row'],
        col=data['col'],
        title=data['title'],
        type=data['type'],
        content=data['content']
    )
    
    return jsonify({"success": True, "note": note})

@bp.route('/api/plant-notes/<farm_id>/<note_id>', methods=['PUT'])
def update_plant_note_route(farm_id, note_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required"}), 401
    
    # Check if user owns this farm
    farm = get_farm_by_id(farm_id)
    if not farm or str(farm['user_id']) != session['user_id']:
        return jsonify({"success": False, "error": "Access denied"}), 403
    
    # Check if note exists and belongs to this farm
    note = get_plant_note(note_id)
    if not note or str(note['farm_id']) != farm_id:
        return jsonify({"success": False, "error": "Note not found"}), 404
    
    data = request.json
    
    # Validate required fields
    required_fields = ['title', 'type', 'content']
    for field in required_fields:
        if field not in data:
            return jsonify({"success": False, "error": f"Missing required field: {field}"}), 400
    
    # Update the note
    updated_note = update_plant_note(
        note_id=note_id,
        title=data['title'],
        type=data['type'],
        content=data['content']
    )
    
    if updated_note:
        return jsonify({"success": True, "note": updated_note})
    else:
        return jsonify({"success": False, "error": "Failed to update note"}), 500

@bp.route('/api/plant-notes/<farm_id>/<note_id>', methods=['DELETE'])
def delete_plant_note_route(farm_id, note_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required"}), 401
    
    # Check if user owns this farm
    farm = get_farm_by_id(farm_id)
    if not farm or str(farm['user_id']) != session['user_id']:
        return jsonify({"success": False, "error": "Access denied"}), 403
    
    # Check if note exists and belongs to this farm
    note = get_plant_note(note_id)
    if not note or str(note['farm_id']) != farm_id:
        return jsonify({"success": False, "error": "Note not found"}), 404
    
    # Delete the note
    success = delete_plant_note(note_id)
    
    if success:
        return jsonify({"success": True})
    else:
        return jsonify({"success": False, "error": "Failed to delete note"}), 500


# Farmer Select Consultant routes
@bp.route('/select-consultant')
def select_consultant():
    if 'user_id' not in session:
        flash('Please log in to select a consultant', 'error')
        return redirect(url_for('auth.login'))
    
    # Get user info
    user = get_user_by_id(session['user_id'])
    
    # Get filter parameters
    location = request.args.get('location', '')
    specialization = request.args.get('specialization', '')
    experience = request.args.get('experience', '')
    
    # Build query
    query = {}
    if location:
        query['location'] = location
    if specialization:
        query['specialization'] = specialization
    if experience:
        try:
            query['experience'] = {'$gte': int(experience)}
        except ValueError:
            pass
    
    # Get consultants based on filters
    if query:
        consultants = list(db['consultants'].find(query))
    else:
        consultants = get_all_consultants()
    
    # Get unique locations and specializations for filtering
    locations = list(db['consultants'].distinct('location'))
    specializations = list(db['consultants'].distinct('specialization'))
    
    return render_template(
        'farm/select_consultant.html',
        user=user,
        consultants=consultants,
        locations=locations,
        specializations=specializations,
        request=request
    )

@bp.route('/assign-consultant/<consultant_id>', methods=['POST'])
def assign_consultant(consultant_id):
    if 'user_id' not in session:
        flash('Please log in to select a consultant', 'error')
        return redirect(url_for('auth.login'))
    
    # Check if consultant exists
    consultant = get_consultant_by_id(consultant_id)
    if not consultant:
        flash('Consultant not found', 'error')
        return redirect(url_for('farm.select_consultant'))
    
    # Assign consultant to farmer
    if assign_consultant_to_farmer(session['user_id'], consultant_id):
        flash(f'Successfully assigned {consultant["name"]} as your consultant', 'success')
    else:
        flash('Error assigning consultant', 'error')
    
    return redirect(url_for('farm.dashboard'))


# Function to check and generate notifications for upcoming tasks
def check_upcoming_tasks():
    """
    Check for upcoming tasks and generate notifications
    This function can be scheduled to run periodically using a task scheduler
    """
    print("Checking for upcoming tasks...")
    # Get all users
    users = list(db.users.find({}))
    
    for user in users:
        user_id = str(user['_id'])
        # Get user's farms
        farms = get_farms_by_user(user_id)
        
        for farm in farms:
            farm_id = str(farm['_id'])
            # Get farm schedule
            schedule = get_schedule_by_farm_id(farm_id)
            
            if schedule and 'tasks' in schedule:
                # Check for upcoming tasks in the next 3 days
                upcoming_date = datetime.now() + timedelta(days=3)
                
                for task in schedule['tasks']:
                    if task.get('status') == 'pending':
                        try:
                            due_date = datetime.strptime(task.get('due_date'), '%Y-%m-%d')
                            # If task is due within 3 days and no alert exists for it
                            if due_date <= upcoming_date and due_date >= datetime.now():
                                # Check if notification already exists for this task
                                existing_alert = db.alerts.find_one({
                                    "user_id": ObjectId(user_id),
                                    "farm_id": ObjectId(farm_id),
                                    "type": "task_reminder",
                                    "message": {'$regex': task.get('title')}
                                })
                                
                                if not existing_alert:
                                    # Create notification
                                    create_alert(
                                        user_id,
                                        farm_id,
                                        f"Upcoming task reminder: {task.get('title')} for {farm.get('farm_name')} due on {task.get('due_date')}",
                                        "task_reminder",
                                        due_date
                                    )
                                    print(f"Created notification for task: {task.get('title')}")
                        except (ValueError, TypeError) as e:
                            print(f"Error processing task date: {e}")
    
    print("Finished checking upcoming tasks")

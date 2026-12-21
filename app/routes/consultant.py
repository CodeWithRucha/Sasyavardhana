"""Consultant accounts: log in, dashboard, profile, and viewing/commenting on assigned farms."""
from datetime import datetime

from bson.objectid import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db.farm_planner import (
    authenticate_consultant, consultants_collection, create_comment, create_consultant, db,
    get_comments_by_farm, get_consultant_by_email, get_consultant_by_id, get_farm_by_id,
    get_farm_details_by_id, get_farmers_by_consultant, get_farms_by_user, get_schedule_by_farm_id,
    get_user_by_id,
)
from app.services.farm_planning import calculate_farm_layout

bp = Blueprint("consultant", __name__)


# Consultant Routes
@bp.route('/consultant/login', methods=['GET', 'POST'])
def consultant_login():
    if 'consultant_id' in session:
        # If consultant is already logged in, redirect to dashboard
        return redirect(url_for('consultant.consultant_dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        consultant = authenticate_consultant(email, password)
        
        if consultant:
            session['consultant_id'] = str(consultant['_id'])
            session.pop('user_id', None)  # Ensure user session is cleared
            flash('Logged in successfully as consultant!', 'success')
            return redirect(url_for('consultant.consultant_dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('consultant/login.html')

@bp.route('/consultant/signup', methods=['GET', 'POST'])
def consultant_signup():
    if 'consultant_id' in session:
        # If consultant is already logged in, redirect to dashboard
        return redirect(url_for('consultant.consultant_dashboard'))
        
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        location = request.form.get('location')
        specialization = request.form.get('specialization')
        experience = request.form.get('experience')
        
        # Check if consultant already exists
        if get_consultant_by_email(email):
            flash('Email already registered. Please log in.', 'error')
            return redirect(url_for('consultant.consultant_login'))
        
        # Create new consultant
        consultant_id = create_consultant(name, email, password, phone, location, specialization, experience)
        
        if consultant_id:
            # Log consultant in
            session['consultant_id'] = consultant_id
            session.pop('user_id', None)  # Ensure user session is cleared
            flash('Consultant account created successfully!', 'success')
            return redirect(url_for('consultant.consultant_dashboard'))
        else:
            flash('Error creating account. Please try again.', 'error')
    
    return render_template('consultant/signup.html')

@bp.route('/consultant/dashboard')
def consultant_dashboard():
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to access the dashboard', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get consultant info
    consultant = get_consultant_by_id(session['consultant_id'])
    if not consultant:
        session.pop('consultant_id', None)
        flash('Consultant not found. Please log in again.', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get assigned farmers
    farmers = get_farmers_by_consultant(session['consultant_id'])
    
    # Add farm count to each farmer
    total_farms = 0
    for farmer in farmers:
        farms = get_farms_by_user(str(farmer['_id']))
        farmer['farm_count'] = len(farms)
        total_farms += len(farms)
    
    # Get recent comments made by this consultant
    pipeline = [
        {"$match": {"consultant_id": ObjectId(session['consultant_id'])}},
        {"$lookup": {
            "from": "farms",
            "localField": "farm_id",
            "foreignField": "_id",
            "as": "farm"
        }},
        {"$unwind": "$farm"},
        {"$lookup": {
            "from": "users",
            "localField": "farm.user_id",
            "foreignField": "_id",
            "as": "farmer"
        }},
        {"$unwind": "$farmer"},
        {"$project": {
            "content": 1,
            "created_at": 1,
            "farm_id": 1,
            "farm_name": "$farm.farm_name",
            "farmer_name": "$farmer.name",
        }},
        {"$sort": {"created_at": -1}},
        {"$limit": 5}
    ]
    
    recent_comments = list(db["comments"].aggregate(pipeline))
    
    return render_template(
        'consultant/dashboard.html',
        consultant=consultant,
        farmers=farmers,
        total_farms=total_farms,
        recent_comments=recent_comments
    )

@bp.route('/consultant/profile')
def consultant_profile():
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to access your profile', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get consultant info
    consultant = get_consultant_by_id(session['consultant_id'])
    if not consultant:
        session.pop('consultant_id', None)
        flash('Consultant not found. Please log in again.', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # You can expand this route to include profile editing functionality
    
    return render_template(
        'consultant/profile.html',
        consultant=consultant
    )

@bp.route('/consultant/profile/update', methods=['POST'])
def update_consultant_profile():
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to update your profile', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get form data
    name = request.form.get('name')
    phone = request.form.get('phone')
    location = request.form.get('location')
    specialization = request.form.get('specialization')
    experience = request.form.get('experience')
    
    # Update consultant
    try:
        result = consultants_collection.update_one(
            {"_id": ObjectId(session['consultant_id'])},
            {"$set": {
                "name": name,
                "phone": phone,
                "location": location,
                "specialization": specialization,
                "experience": int(experience),
                "updated_at": datetime.now()
            }}
        )
        
        if result.modified_count > 0:
            flash('Profile updated successfully', 'success')
        else:
            flash('No changes made to profile', 'info')
    except Exception as e:
        flash(f'Error updating profile: {str(e)}', 'error')
    
    return redirect(url_for('consultant.consultant_profile'))

@bp.route('/consultant/profile/change-password', methods=['POST'])
def change_consultant_password():
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to change your password', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get form data
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    # Verify passwords match
    if new_password != confirm_password:
        flash('New passwords do not match', 'error')
        return redirect(url_for('consultant.consultant_profile'))
    
    # Get consultant
    consultant = get_consultant_by_id(session['consultant_id'])
    if not consultant:
        session.pop('consultant_id', None)
        flash('Consultant not found. Please log in again.', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Verify current password
    if not check_password_hash(consultant['password'], current_password):
        flash('Current password is incorrect', 'error')
        return redirect(url_for('consultant.consultant_profile'))
    
    # Update password
    try:
        result = consultants_collection.update_one(
            {"_id": ObjectId(session['consultant_id'])},
            {"$set": {
                "password": generate_password_hash(new_password),
                "updated_at": datetime.now()
            }}
        )
        
        if result.modified_count > 0:
            flash('Password changed successfully', 'success')
        else:
            flash('Error changing password', 'error')
    except Exception as e:
        flash(f'Error changing password: {str(e)}', 'error')
    
    return redirect(url_for('consultant.consultant_profile'))

@bp.route('/consultant/farmer/<user_id>')
def consultant_view_farmer(user_id):
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to access farmer details', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get consultant info
    consultant = get_consultant_by_id(session['consultant_id'])
    
    # Get farmer info - ensure we're using a string ID
    try:
        if not ObjectId.is_valid(user_id):
            flash('Invalid farmer ID', 'error')
            return redirect(url_for('consultant.consultant_dashboard'))
        
        farmer = get_user_by_id(user_id)
    except Exception as e:
        print(f"Error retrieving farmer: {str(e)}")
        flash('Error retrieving farmer data', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    if not farmer:
        flash('Farmer not found', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Check if this consultant is assigned to the farmer
    consultant_id_str = str(session['consultant_id'])
    farmer_consultant_id = str(farmer.get('consultant_id', '')) if farmer.get('consultant_id') else ''
    
    if not farmer_consultant_id or farmer_consultant_id != consultant_id_str:
        flash('Access denied: You are not assigned to this farmer', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Get farmer's farms
    farms = get_farms_by_user(user_id)
    
    return render_template(
        'consultant/view_farmer.html',
        consultant=consultant,
        farmer=farmer,
        farms=farms
    )

@bp.route('/consultant/farm/<farm_id>')
def consultant_view_farm(farm_id):
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to access farm details', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get consultant info
    consultant = get_consultant_by_id(session['consultant_id'])
    
    # Get farm details with extended info
    farm = get_farm_details_by_id(farm_id)
    if not farm:
        # If the detailed farm view fails, try getting basic farm info
        farm = get_farm_by_id(farm_id)
        if not farm:
            flash('Farm not found', 'error')
            return redirect(url_for('consultant.consultant_dashboard'))
    
    # Get farmer (user) info - handle both possible farm object structures
    user_id = farm.get('user_id', None)
    if user_id is None and '_id' in farm:
        # Try to get the basic farm info which should have user_id
        basic_farm = get_farm_by_id(farm['_id'])
        if basic_farm and 'user_id' in basic_farm:
            user_id = basic_farm['user_id']
    
    if not user_id:
        flash('Farm owner information not found', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Convert user_id to string if it's an ObjectId
    if isinstance(user_id, ObjectId):
        user_id = str(user_id)
    
    farmer = get_user_by_id(user_id)
    if not farmer:
        flash('Farmer not found', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Check if this consultant is assigned to the farmer
    if 'consultant_id' not in farmer or str(farmer['consultant_id']) != session['consultant_id']:
        flash('Access denied: You are not assigned to this farm', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Get farm schedule
    schedule = get_schedule_by_farm_id(farm_id)
    
    # Ensure dates are serialized to strings (avoid strftime errors in template)
    if farm.get('created_at') and not isinstance(farm['created_at'], str):
        try:
            farm['created_at'] = farm['created_at'].strftime('%B %d, %Y')
        except:
            farm['created_at'] = str(farm['created_at'])
    
    if schedule:
        if schedule.get('planting_date') and not isinstance(schedule['planting_date'], str):
            try:
                schedule['planting_date'] = schedule['planting_date'].strftime('%B %d, %Y')
            except:
                schedule['planting_date'] = str(schedule['planting_date'])
        
        # Process task dates
        if 'tasks' in schedule:
            for task in schedule['tasks']:
                if 'due_date' in task and not isinstance(task['due_date'], str):
                    try:
                        task['due_date'] = task['due_date'].strftime('%b %d, %Y')
                    except:
                        task['due_date'] = str(task['due_date'])
    
    # Process comment dates
    comments = get_comments_by_farm(farm_id)
    for comment in comments:
        if 'created_at' in comment and not isinstance(comment['created_at'], str):
            try:
                comment['created_at'] = comment['created_at'].strftime('%b %d, %Y')
            except:
                comment['created_at'] = str(comment['created_at'])
    
    # Get layout data
    layout = calculate_farm_layout(
        farm['length'], 
        farm['width'], 
        farm['plant_spacing']['length'], 
        farm['plant_spacing']['width']
    )
    
    return render_template(
        'consultant/view_farm.html',
        consultant=consultant,
        farm=farm,
        farmer=farmer,
        schedule=schedule,
        layout=layout,
        comments=comments
    )

@bp.route('/consultant/farm/<farm_id>/comment', methods=['POST'])
def add_comment(farm_id):
    if 'consultant_id' not in session:
        flash('Please log in as a consultant to add comments', 'error')
        return redirect(url_for('consultant.consultant_login'))
    
    # Get content from form
    content = request.form.get('content')
    if not content:
        flash('Comment cannot be empty', 'error')
        return redirect(url_for('consultant.consultant_view_farm', farm_id=farm_id))
    
    # Verify farm exists
    farm = get_farm_by_id(farm_id)
    if not farm:
        flash('Farm not found', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Verify farmer has assigned this consultant
    user_id = str(farm['user_id']) if isinstance(farm['user_id'], ObjectId) else farm['user_id']
    farmer = get_user_by_id(user_id)
    
    if not farmer:
        flash('Farmer not found', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    consultant_id_str = str(session['consultant_id'])
    farmer_consultant_id = str(farmer.get('consultant_id', '')) if farmer.get('consultant_id') else ''
    
    if not farmer_consultant_id or farmer_consultant_id != consultant_id_str:
        flash('Access denied: You are not assigned to this farm', 'error')
        return redirect(url_for('consultant.consultant_dashboard'))
    
    # Create comment
    try:
        comment = create_comment(farm_id, session['consultant_id'], content)
        
        if comment:
            flash('Comment added successfully', 'success')
        else:
            flash('Error adding comment', 'error')
    except Exception as e:
        print(f"Error adding comment: {str(e)}")
        flash('Error adding comment', 'error')
    
    return redirect(url_for('consultant.consultant_view_farm', farm_id=farm_id))

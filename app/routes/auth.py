"""Farmer sign up, log in and log out."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.db.farm_planner import (
    authenticate_user, create_user, get_user_by_email, grape_varieties_collection, save_weather_data,
)
from app.services.weather import get_weather_data

bp = Blueprint("auth", __name__)


@bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        location = request.form.get('location')
        preferred_grape = request.form.get('preferred_grape')
        
        # Check if user already exists
        if get_user_by_email(email):
            flash('Email already registered. Please log in.', 'error')
            return redirect(url_for('auth.login'))
        
        # Create new user
        user_id = create_user(name, email, password, phone, location, preferred_grape)
        
        if user_id:
            # Log user in
            session['user_id'] = user_id
            flash('Account created successfully!', 'success')
            
            # Fetch weather data for user's location and save
            weather_data = get_weather_data(location)
            if weather_data:
                save_weather_data(location, weather_data)
            
            next_url = request.args.get('next', '')
            if next_url.startswith('/') and not next_url.startswith('//'):
                return redirect(next_url)
            return redirect(url_for('farm.dashboard'))
        else:
            flash('Error creating account. Please try again.', 'error')
    
    # Get grape varieties for dropdown
    grape_varieties = list(grape_varieties_collection.find({}, {"name": 1}))
    return render_template('auth/signup.html', grape_varieties=grape_varieties)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = authenticate_user(email, password)
        
        if user:
            session['user_id'] = str(user['_id'])
            flash('Logged in successfully!', 'success')
            
            # Fetch and update weather data
            weather_data = get_weather_data(user['location'])
            if weather_data:
                save_weather_data(user['location'], weather_data)
            
            next_url = request.args.get('next', '')
            if next_url.startswith('/') and not next_url.startswith('//'):
                return redirect(next_url)
            return redirect(url_for('farm.dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('consultant_id', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.index'))

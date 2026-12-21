"""Landing page, home page and error pages."""
from flask import Blueprint, current_app, flash, redirect, render_template, session, url_for

from app.ml.disease_info import class_names

bp = Blueprint("main", __name__)


@bp.route('/')
def index():
    return render_template('landing.html', diseases=class_names)


@bp.route('/farm_planner')
def farm_planner():
    if 'user_id' in session:
        # If user is logged in, redirect to dashboard
        return redirect(url_for('farm.dashboard'))
    return render_template('home.html')


@bp.route('/demo1')
def demo1():
    
    return render_template('home.html')
@bp.route('/main_without_login')
def main_without_login():
    
    return render_template('landing.html')


# Error handlers (registered for the whole app)
@bp.app_errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@bp.app_errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500

@bp.app_errorhandler(KeyError)
def handle_key_error(e):
    # Log the error
    current_app.logger.error(f"KeyError: {str(e)}")
    # Return a user-friendly error message
    flash(f"An error occurred accessing data: {str(e)}", "error")
    return redirect(url_for('main.index')), 302

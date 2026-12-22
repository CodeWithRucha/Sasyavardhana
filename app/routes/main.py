"""Landing page, home page and error pages."""
from flask import Blueprint, current_app, flash, redirect, render_template, session, url_for

bp = Blueprint("main", __name__)


@bp.route('/')
def index():
    return render_template('main/index.html')


@bp.route('/farm_planner')
def farm_planner():
    """Farm planner entry point: the dashboard for farmers, otherwise log in first."""
    if 'user_id' in session:
        return redirect(url_for('farm.dashboard'))
    flash('Log in or create a free account to use the farm planner.', 'info')
    return redirect(url_for('auth.login', next=url_for('farm.dashboard')))


# Old addresses of the two previous home pages
@bp.route('/demo1')
@bp.route('/main_without_login')
def old_home():
    return redirect(url_for('main.index'), code=301)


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

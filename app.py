from flask import Flask
from flask_wtf.csrf import CSRFProtect

from config import Config
from users import login_manager

# Rejects any POST/PUT/DELETE request without a valid CSRF token.
csrf = CSRFProtect()


def create_app():
    """Build the Flask app: load settings, enable security, register routes."""
    Config.validate()  # stop immediately if SECRET_KEY is missing

    app = Flask(__name__)
    app.config.from_object(Config)
    csrf.init_app(app)
    login_manager.init_app(app)  # provides current_user, login_user, @login_required

    import template_filters
    template_filters.register(app)  # |timeago, |initials, |avatar_hue for templates

    # Each feature area lives in its own file under routes/.
    from routes.main import bp as main_bp
    from routes.auth import bp as auth_bp
    from routes.concerts import bp as concerts_bp
    from routes.attendance import bp as attendance_bp
    from routes.wishlist import bp as wishlist_bp
    from routes.social import bp as social_bp
    from routes.add_concert import bp as add_concert_bp

    for bp in (main_bp, auth_bp, concerts_bp, attendance_bp, wishlist_bp, social_bp, add_concert_bp):
        app.register_blueprint(bp)

    return app


# Module-level app so `python app.py` and Gunicorn (`gunicorn app:app`) both work.
app = create_app()

if __name__ == "__main__":
    # Port 5001: macOS AirPlay Receiver occupies port 5000.
    app.run(debug=True, port=5001)

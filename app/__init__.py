"""Trek Buddy – Trekking Management Application."""

import os
from flask import Flask
from flask_login import LoginManager

from .models import db_init, get_user_by_id

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


def create_app():
    """Application factory."""
    app = Flask(__name__, instance_relative_config=True)

    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "trek-buddy-dev-secret-key-change-in-prod")
    app.config["DATABASE"] = os.path.join(app.instance_path, "trekbuddy.db")

    # Ensure the instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialise the database (creates tables + seeds admin on first run)
    db_init(app.config["DATABASE"])

    # Flask-Login setup
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return get_user_by_id(app.config["DATABASE"], int(user_id))

    # Register blueprints
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.staff import staff_bp
    from .routes.user import user_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(staff_bp, url_prefix="/staff")
    app.register_blueprint(user_bp, url_prefix="/user")

    # Root redirect
    from flask import redirect, url_for

    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    return app

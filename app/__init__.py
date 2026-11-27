from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from .config import Config
from .extensions import db
from .models import Admin

login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Silakan login terlebih dahulu."
    login_manager.login_message_category = "warning"

    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.context_processor
    def inject_model_artifact_status():
        artifact_paths = {
            "Model CNN": app.config["MODEL_PATH"],
            "Tokenizer": app.config["TOKENIZER_PATH"],
            "Konfigurasi Model": app.config["MODEL_CONFIG_PATH"],
        }
        missing = [name for name, path in artifact_paths.items() if not path.exists()]
        return {
            "model_artifacts_ready": not missing,
            "missing_model_artifacts": missing,
        }

    register_cli(app)

    return app


@login_manager.user_loader
def load_user(admin_id):
    return db.session.get(Admin, int(admin_id))


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Create database tables."""
        with app.app_context():
            db.create_all()
        print("Database tables created.")

    @app.cli.command("create-admin")
    def create_admin():
        """Create an admin account interactively."""
        import getpass

        from werkzeug.security import generate_password_hash

        with app.app_context():
            name = input("Name: ").strip()
            email = input("Email: ").strip().lower()
            password = getpass.getpass("Password: ")

            if not name or not email or not password:
                raise SystemExit("Name, email, and password are required.")

            if Admin.query.filter_by(email=email).first():
                raise SystemExit("Admin with this email already exists.")

            admin = Admin(
                name=name,
                email=email,
                password=generate_password_hash(password),
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin account created.")

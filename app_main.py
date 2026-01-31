import os
import importlib
from flask import Flask
from models import db

# Blueprints auto-import list
MODULES = [
    ('routes_register', 'bp_register'),
    ('routes_login', 'bp_login'),
    ('routes_profile', 'profile_bp'),
    ('routes_add_slot', 'bp_add_slot'),
    ('routes_view_slots', 'bp_view_slots'),
    ('routes_book_slot', 'bp_book'),
    ('routes_feedback', 'bp_feedback'),
    ('routes_update_slot', 'bp_update_slot'),

    # ✅ Google OAuth Blueprint
    ('routes_google_auth', 'bp_google_auth'),
]


def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')

    # Secret key
    app.secret_key = os.environ.get('FLASK_SECRET', 'dev-secret-key')

    # Database config
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URI', 'sqlite:///database.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # ---------------------------------------
    #  GOOGLE OAuth Configuration
    # ---------------------------------------
    # ------------------------------
# Hard-coded Google OAuth creds
# ------------------------------
    app.config['GOOGLE_CLIENT_ID'] = "591195361987-jn1mfe024m894s476h0gl1ss65gjtt8c.apps.googleusercontent.com"
    app.config['GOOGLE_CLIENT_SECRET'] = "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"


    # Path to OAuth credentials JSON
    app.config['GOOGLE_OAUTH_JSON'] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "client_secret_google.json"
)


    if not os.path.exists(app.config['GOOGLE_OAUTH_JSON']):
        print("\n[WARNING] Google OAuth JSON file NOT found!")
        print("Expected at:", app.config['GOOGLE_OAUTH_JSON'])
        print("Google SSO will NOT work until the file is placed correctly.\n")

    # Initialize DB
    db.init_app(app)

    # Auto-register Blueprints
    for module_name, blueprint_name in MODULES:
        try:
            mod = importlib.import_module(module_name)
            bp = getattr(mod, blueprint_name)
            app.register_blueprint(bp)
            print(f"[app_main] Registered blueprint {blueprint_name} from {module_name}")
        except ModuleNotFoundError:
            print(f"[app_main] Module {module_name}.py not found — skipped.")
        except AttributeError:
            print(f"[app_main] ERROR: Module {module_name} exists but missing blueprint {blueprint_name}.")
        except Exception as e:
            print(f"[app_main] Failed to register {blueprint_name} from {module_name}: {e}")

    # ⭐⭐⭐ ADD THIS PART ⭐⭐⭐
    from routes_google_auth import init_oauth
    init_oauth(app)
    # ⭐⭐⭐ END ⭐⭐⭐

    # Debug endpoint listing
    print("\n[app_main] Registered routes:")
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: (str(r), r.endpoint)):
        print(f"  {rule.endpoint:30} -> {rule}")

    return app


if __name__ == '__main__':
    app = create_app()

    # Ensure DB tables
    with app.app_context():
        try:
            db.create_all()
            print("[app_main] Database initialized successfully.")
        except Exception as e:
            print("[app_main] ERROR creating DB tables:", e)

    app.run(debug=True)

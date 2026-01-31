# routes_google_auth.py
from flask import Blueprint, redirect, url_for, session, request
from authlib.integrations.flask_client import OAuth
from models import db, User
from datetime import datetime

bp_google_auth = Blueprint('bp_google_auth', __name__)

oauth = OAuth()
google = None


def init_oauth(app):
    global google

    oauth.init_app(app)

    # Fully correct Google OIDC configuration
    google = oauth.register(
        name="google",
        client_id=app.config["GOOGLE_CLIENT_ID"],
        client_secret=app.config["GOOGLE_CLIENT_SECRET"],

        # THIS loads Google auth, token, jwks, userinfo automatically
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",

        client_kwargs={
            "scope": "openid email profile"
        }
    )


@bp_google_auth.route("/login/google")
def google_login():
    redirect_uri = url_for("bp_google_auth.google_callback", _external=True)

    print("\n==== GOOGLE DEBUG ====")
    print("Redirect URI:", redirect_uri)
    print("======================\n")

    # Generate secure login URL
    return google.authorize_redirect(redirect_uri)


@bp_google_auth.route("/login/google/callback")
def google_callback():
    try:
        token = google.authorize_access_token()
    except Exception as e:
        print("GOOGLE AUTH ERROR:", e)
        # If state mismatch or other issue → restart login
        return redirect(url_for("bp_google_auth.google_login"))

    # Fetch Google user info reliably
    user_info = google.userinfo()

    google_email = user_info["email"]
    google_name = user_info.get("name", "Google User")

    # Check if user already exists
    user = User.query.filter_by(email=google_email).first()

    if not user:
        # Store info temporarily for register.html
        session["pre_fill_name"] = google_name
        session["pre_fill_email"] = google_email

        # Send user to registration page
        return redirect(url_for("register_bp.register"))


    # Existing user → login
    session["user_id"] = user.id
    session["user_name"] = user.name
    session["user_role"] = user.role

    return redirect(url_for("profile_bp.dashboard"))

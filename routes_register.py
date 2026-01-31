# routes_register.py (SCRUM-7) owner: AN (Atharv Nair)
from flask import Blueprint, render_template, request, redirect, url_for
from werkzeug.security import generate_password_hash
from models import db, User
import re

bp_register = Blueprint('register_bp', __name__)

def validate_password_strength(password):
    """
    Validates password strength.
    Returns (True, None) if valid, else (False, message).
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[@#$%^&*!?]", password):
        return False, "Password must contain at least one special character (@#$%^&*!?)."
    if " " in password:
        return False, "Password must not contain spaces."
    return True, None


@bp_register.route('/')
def home():
    return render_template('home.html')


@bp_register.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if not name or not email or not password:
            return "All fields required", 400

        if User.query.filter_by(email=email).first():
            return "User already exists! Try logging in.", 400

        # ✅ Check password strength
        valid, msg = validate_password_strength(password)
        if not valid:
            return f"Registration failed: {msg}", 400

        # All good — register user
        hashed_password = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login_bp.login'))

    return render_template('register.html')

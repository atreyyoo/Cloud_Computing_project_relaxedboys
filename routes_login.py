# routes_login.py  (SCRUM-8)  owner: BD (Bikram Dutta)
from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.security import check_password_hash
from datetime import datetime, timedelta
from models import db, User

bp_login = Blueprint('login_bp', __name__)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION = timedelta(minutes=10)

@bp_login.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        if not user:
            # Invalid email — don't disclose if user exists
            return render_template('login.html', error="Invalid email or password!")

        # Check if account is locked
        if user.lockout_until and user.lockout_until > datetime.utcnow():
            remaining = int((user.lockout_until - datetime.utcnow()).seconds / 60)
            return render_template('login.html', error=f"Account locked. Try again in {remaining} minutes.")

        # Verify password (hashed)
        if check_password_hash(user.password, password):
            # ✅ Successful login — reset attempts
            user.failed_attempts = 0
            user.lockout_until = None
            db.session.commit()

            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_role'] = getattr(user, 'role', None)

            print(f"[LOGIN DEBUG] User {user.email} logged in successfully.")
            return redirect(url_for('profile_bp.dashboard'))
        else:
            # ❌ Failed password attempt
            user.failed_attempts += 1
            if user.failed_attempts >= MAX_FAILED_ATTEMPTS:
                user.lockout_until = datetime.utcnow() + LOCKOUT_DURATION
                db.session.commit()
                return render_template('login.html', error="Account locked for 10 minutes due to too many failed attempts.")
            else:
                db.session.commit()
                remaining = MAX_FAILED_ATTEMPTS - user.failed_attempts
                return render_template('login.html', error=f"Invalid email or password! {remaining} attempts left.")

    return render_template('login.html')


@bp_login.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_bp.login'))

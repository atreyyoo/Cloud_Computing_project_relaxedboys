# routes_add_slot.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models import db, Slot, User
from datetime import datetime

bp_add_slot = Blueprint('add_slot_bp', __name__)

@bp_add_slot.route('/add_slot', methods=['GET', 'POST'])
def add_slot():
    """Allows tutors to add available tutoring slots."""
    user_id = session.get('user_id')
    if not user_id:
        flash("Please log in to add a slot.", "warning")
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user:
        flash("User not found. Please log in again.", "danger")
        return redirect(url_for('login_bp.login'))

    # ✅ Ensure only tutors can add slots
    if user.role != 'tutor':
        flash("Only tutors can add slots. Please become a tutor first.", "warning")
        return redirect(url_for('profile_bp.become_tutor'))

    if request.method == 'POST':
        date = request.form.get('date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        subject = request.form.get('subject')

        # Validate required fields
        if not (date and start_time and end_time):
            flash("All fields (date, start time, end time) are required.", "danger")
            return redirect(url_for('add_slot_bp.add_slot'))

        # Optional: basic date/time validation
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            flash("Invalid date format (use YYYY-MM-DD).", "danger")
            return redirect(url_for('add_slot_bp.add_slot'))

        # ✅ Create the slot
        new_slot = Slot(
            tutor_id=user.id,
            date=date,
            start_time=start_time,
            end_time=end_time,
            subject=subject,
            is_booked=False,
            created_at=datetime.utcnow()
        )

        db.session.add(new_slot)
        db.session.commit()

        flash("Slot added successfully!", "success")
        return redirect(url_for('profile_bp.dashboard'))

    return render_template('add_slot.html', user=user)

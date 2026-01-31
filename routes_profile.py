from flask import Blueprint, render_template, session, redirect, url_for, request
from models import db, User, Slot
from datetime import datetime

profile_bp = Blueprint('profile_bp', __name__)

@profile_bp.route('/dashboard')
def dashboard():
    """Role-aware dashboard for students and tutors."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user:
        return redirect(url_for('login_bp.login'))

    role = user.role or 'student'
    session['user_role'] = role  # keep session in sync
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # ---------- If tutor: show their own slots ----------
    if role == 'tutor':
        tutoring_sessions = (
            Slot.query.filter(Slot.tutor_id == user.id)
            .order_by(Slot.date, Slot.start_time)
            .all()
        )
        tutors = []
        available_slots = []

    # ---------- If student: show booked + available slots ----------
    else:
        # Student’s booked sessions
        tutoring_sessions = (
            Slot.query.filter(Slot.student_id == user.id)
            .order_by(Slot.date, Slot.start_time)
            .all()
        )

        # Available (unbooked, future) slots
        available_slots = (
            Slot.query.filter(Slot.is_booked == False)
            .order_by(Slot.date, Slot.start_time)
            .all()
        )

        slots_with_tutors = []
        current_time = datetime.now()

        for s in available_slots:
            try:
                slot_datetime = datetime.strptime(f"{s.date} {s.start_time}", "%Y-%m-%d %H:%M")
                if slot_datetime < current_time:
                    continue  # skip past slots
            except Exception:
                pass

            tutor = s.tutor or User.query.get(s.tutor_id)
            tutor_name = tutor.name if tutor else "Unknown"

            slots_with_tutors.append({
                'id': s.id,
                'tutor_name': tutor_name,
                'subject': s.subject or 'N/A',
                'date': s.date,
                'start_time': s.start_time,
                'end_time': s.end_time
            })

        available_slots = slots_with_tutors

        # Tutors the student has booked with
        tutor_ids = {s.tutor_id for s in tutoring_sessions if s.tutor_id}
        tutors = User.query.filter(User.id.in_(tutor_ids)).all() if tutor_ids else []

    # ---------- Render dashboard ----------
    return render_template(
        'dashboard.html',
        name=user.name,
        user=user,
        role=role,
        tutoring_sessions=tutoring_sessions,
        tutors=tutors,
        available_slots=available_slots,
    )


# ✅ Add this route
@profile_bp.route('/become_tutor', methods=['GET', 'POST'])
@profile_bp.route('/become_tutor', methods=['GET', 'POST'])
@profile_bp.route('/become_tutor')
def become_tutor():
    """Convert a student account into a tutor account."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user:
        return redirect(url_for('login_bp.login'))

    # Update role
    user.role = 'tutor'
    db.session.commit()

    # Update session variable so dashboard reflects new role immediately
    session['user_role'] = 'tutor'

    return render_template('become_tutor.html', name=user.name, role=user.role)

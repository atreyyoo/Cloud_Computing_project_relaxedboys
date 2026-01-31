from flask import Blueprint, render_template, request, redirect, url_for, session
from models import db, Slot, User, Feedback
from datetime import datetime

bp_feedback = Blueprint('feedback_bp', __name__)


# ---------------------- Helper ----------------------
def require_login():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return user_id


def parse_slot_datetime(slot):
    """Safely combine date + time into a datetime object."""
    try:
        date_str = slot.date.strip()
        time_str = slot.end_time.strip()

        # Normalize time to HH:MM format (handles single-digit hours/minutes)
        parts = time_str.split(':')
        if len(parts) == 2:
            h, m = parts
            time_str = f"{int(h):02d}:{int(m):02d}"

        return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except Exception:
        return None


# ---------------------- Submit Feedback (Student → Tutor) ----------------------
@bp_feedback.route('/feedback/submit/<int:session_id>', methods=['GET', 'POST'])
def submit_feedback(session_id):
    """Students (and optionally tutors) submit 1–5 feedback (numeric rating only) for a completed session."""
    user_id = require_login()
    if not user_id:
        return redirect(url_for('login_bp.login'))

    slot = Slot.query.get(session_id)
    if not slot:
        return "Session not found", 404

    student_id = getattr(slot, 'student_id', None)
    tutor_id = getattr(slot, 'tutor_id', None)
    is_student = student_id is not None and int(student_id) == int(user_id)
    is_tutor = tutor_id is not None and int(tutor_id) == int(user_id)

    if not (is_student or is_tutor):
        return "Not authorized to rate this session", 403

    # ✅ Block feedback if session hasn't ended yet
    session_dt = parse_slot_datetime(slot)
    if session_dt and session_dt > datetime.now():
        return render_template(
            'feedback_submit.html',
            slot=slot,
            error="You can only rate a session after it has ended."
        )

    # Prevent duplicate rating
    existing = Feedback.query.filter_by(session_id=session_id, user_id=user_id).first()

    if request.method == 'POST':
        if existing:
            return render_template('feedback_submit.html', slot=slot, already=True)

        try:
            score = int(request.form.get('score') or 0)
        except Exception:
            score = 0

        if score < 1 or score > 5:
            return render_template('feedback_submit.html', slot=slot, error="Score must be between 1 and 5.")

        role = 'student' if is_student else 'tutor'
        fb = Feedback(session_id=session_id, user_id=user_id, role=role, score=score)

        try:
            db.session.add(fb)
            db.session.commit()
            return render_template('feedback_submit.html', slot=slot, success=True)
        except Exception:
            db.session.rollback()
            return render_template('feedback_submit.html', slot=slot, error="Failed to save feedback.")

    return render_template('feedback_submit.html', slot=slot, already=bool(existing))


# ---------------------- Tutor Feedback View ----------------------
@bp_feedback.route('/feedback/my')
def tutor_feedback():
    """Tutor views all feedback received from students."""
    user_id = require_login()
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user or user.role != 'tutor':
        return "Access denied", 403

    # ✅ Fetch all feedback given by students for this tutor’s sessions
    tutor_sessions = [s.id for s in Slot.query.filter_by(tutor_id=user_id).all()]

    feedbacks = Feedback.query.filter(
        Feedback.session_id.in_(tutor_sessions),
        Feedback.role == 'student'
    ).order_by(Feedback.created_at.desc()).all()

    return render_template('tutor_feedback_list.html', feedbacks=feedbacks)


# ---------------------- Rate Student (Tutor → Learner) ----------------------
@bp_feedback.route('/rate/student/<int:session_id>', methods=['GET', 'POST'])
def rate_student(session_id):
    """Tutor rates a student (1–5) for a specific session."""
    user_id = require_login()
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user or user.role != 'tutor':
        return "Access denied", 403

    slot = Slot.query.get(session_id)
    if not slot:
        return "Session not found", 404

    # Ensure tutor owns the slot
    tutor_id = slot.tutor_id
    if int(tutor_id) != int(user_id):
        return "Not authorized", 403

    # ✅ Block tutor rating if session not ended yet
    session_dt = parse_slot_datetime(slot)
    if session_dt and session_dt > datetime.now():
        return render_template(
            'rate_student.html',
            slot=slot,
            error="You can only rate a session after it has ended."
        )

    existing = Feedback.query.filter_by(session_id=session_id, user_id=user_id).first()

    if request.method == 'POST':
        if existing:
            return render_template('rate_student.html', slot=slot, error="You have already rated this session.")

        try:
            rating_val = int(request.form.get('rating') or 0)
        except Exception:
            rating_val = 0

        if rating_val < 1 or rating_val > 5:
            return render_template('rate_student.html', slot=slot, error="Rating must be between 1 and 5.")

        fb = Feedback(session_id=session_id, user_id=user_id, role='tutor', score=rating_val)

        try:
            db.session.add(fb)
            db.session.commit()
            return render_template('rate_student.html', slot=slot, success=True)
        except Exception:
            db.session.rollback()
            return render_template('rate_student.html', slot=slot, error="Failed to save rating.")

    return render_template('rate_student.html', slot=slot, already=bool(existing))


# ---------------------- Admin Feedback Overview ----------------------
@bp_feedback.route('/admin/feedback')
def admin_feedback():
    """Admin view: see all feedback submitted by students and tutors."""
    user_id = require_login()
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user or user.role != 'admin':
        return "Access denied", 403

    all_feedback = Feedback.query.order_by(Feedback.created_at.desc()).all()
    combined = []

    for fb in all_feedback:
        slot = Slot.query.get(fb.session_id)
        tutor = slot.tutor if slot and slot.tutor else None
        student = slot.student if slot and slot.student else None

        combined.append({
            'session_id': fb.session_id,
            'tutor_name': tutor.name if tutor else 'Unknown',
            'student_name': student.name if student else 'Unknown',
            'feedback_score': fb.score,
            'feedback_role': fb.role,
            'feedback_date': fb.created_at
        })

    return render_template('admin_feedback.html', rows=combined)

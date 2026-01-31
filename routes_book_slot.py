# routes_book_slot.py  (SCRUM-12)  owner: BH (Bhuvan Hebbar)
from flask import Blueprint, render_template, request, redirect, url_for, session
from models import db, Slot, User
from sqlalchemy.exc import SQLAlchemyError

bp_book = Blueprint('book_bp', __name__)

@bp_book.route('/book/<int:slot_id>', methods=['GET', 'POST'])
def book_slot(slot_id):
    """Book a tutoring slot, link tutor <-> student, and refresh dashboard."""
    slot = Slot.query.get(slot_id)
    if not slot:
        return render_template('book_error.html', message="Slot not found."), 404

    # Ensure logged in
    if 'user_id' not in session:
        return redirect(url_for('login_bp.login'))

    current_user_id = int(session.get('user_id'))
    tutor_id = getattr(slot, 'tutor_id', None)
    if tutor_id is None and getattr(slot, 'tutor', None):
        tutor_id = getattr(slot.tutor, 'id', None)

    # Prevent tutor from booking own slot
    if tutor_id and tutor_id == current_user_id:
        return render_template('book_error.html', message="You cannot book your own slot."), 400

    if request.method == 'POST':
        try:
            # Recheck booking status
            slot = Slot.query.get(slot_id)
            if getattr(slot, 'is_booked', False):
                return render_template('book_error.html', message="This slot is already booked."), 400

            slot.is_booked = True
            slot.student_id = current_user_id

            # Link tutor and student
            tutor_user = User.query.get(tutor_id) if tutor_id else None
            student_user = User.query.get(current_user_id)

            if tutor_user and student_user:
                # Relationship handling (if relationships are later defined)
                if hasattr(student_user, 'tutors') and tutor_user not in student_user.tutors:
                    student_user.tutors.append(tutor_user)
                if hasattr(tutor_user, 'students') and student_user not in tutor_user.students:
                    tutor_user.students.append(student_user)

            db.session.commit()

            # ✅ Refresh dashboard data (show updated state)
            tutoring_sessions = (
                Slot.query.filter(Slot.student_id == current_user_id)
                .order_by(Slot.date, Slot.start_time)
                .all()
            )
            available_slots = (
                Slot.query.filter(Slot.is_booked == False)
                .order_by(Slot.date, Slot.start_time)
                .all()
            )
            tutor_ids = {s.tutor_id for s in tutoring_sessions if s.tutor_id}
            tutors = User.query.filter(User.id.in_(tutor_ids)).all() if tutor_ids else []

            return render_template(
                'dashboard.html',
                name=student_user.name,
                user=student_user,
                role='student',
                tutoring_sessions=tutoring_sessions,
                tutors=tutors,
                available_slots=available_slots,
            )

        except SQLAlchemyError:
            db.session.rollback()
            return render_template('book_error.html', message="Database error during booking."), 500

    # GET → show confirmation page
    return render_template('book_confirm.html', slot=slot)

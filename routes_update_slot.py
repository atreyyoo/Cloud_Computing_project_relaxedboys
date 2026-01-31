# routes_update_slot.py
from flask import Blueprint, render_template, request, redirect, url_for, session
from models import db, Slot, User

bp_update_slot = Blueprint('update_slot_bp', __name__)

# ----------------------------
# Show all slots (tutor view)
# ----------------------------
@bp_update_slot.route('/edit_slots')
def edit_slots():
    """Tutor view: list all added slots with edit and delete options."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login_bp.login'))

    user = User.query.get(user_id)
    if not user or user.role != 'tutor':
        return "Access denied", 403

    slots = Slot.query.filter_by(tutor_id=user.id).order_by(Slot.date, Slot.start_time).all()
    return render_template('edit_slots.html', user=user, slots=slots)


# ----------------------------
# Edit a specific slot
# ----------------------------
@bp_update_slot.route('/edit_slot/<int:slot_id>', methods=['GET', 'POST'])
def edit_slot(slot_id):
    """Edit a specific tutoring slot."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login_bp.login'))

    slot = Slot.query.get(slot_id)
    if not slot or slot.tutor_id != user_id:
        return "Access denied or slot not found", 403

    if request.method == 'POST':
        # Update slot info
        slot.date = request.form.get('date', slot.date)
        slot.start_time = request.form.get('start_time', slot.start_time)
        slot.end_time = request.form.get('end_time', slot.end_time)
        slot.subject = request.form.get('subject', slot.subject)

        try:
            db.session.commit()
            return redirect(url_for('update_slot_bp.edit_slots'))
        except Exception as e:
            db.session.rollback()
            return f"Error updating slot: {e}", 500

    return render_template('edit_slot_form.html', slot=slot)


# ----------------------------
# Delete a specific slot
# ----------------------------
@bp_update_slot.route('/delete_slot/<int:slot_id>', methods=['POST'])
def delete_slot(slot_id):
    """Delete a tutoring slot."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login_bp.login'))

    slot = Slot.query.get(slot_id)
    if not slot or slot.tutor_id != user_id:
        return "Access denied or slot not found", 403

    try:
        db.session.delete(slot)
        db.session.commit()
        return redirect(url_for('update_slot_bp.edit_slots'))
    except Exception as e:
        db.session.rollback()
        return f"Error deleting slot: {e}", 500

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# =============================
# 🧑 USER MODEL
# =============================
class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=True)  # 'student' or 'tutor'
    contact = db.Column(db.String(120), nullable=True)
    subject = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # 🔐 Account lockout tracking
    failed_attempts = db.Column(db.Integer, default=0)
    lockout_until = db.Column(db.DateTime, nullable=True)

    # ✅ Tutor & student slots
    slots_as_tutor = db.relationship(
        'Slot',
        foreign_keys='Slot.tutor_id',
        backref='tutor_user',
        lazy=True,
        cascade='all, delete-orphan'
    )

    slots_as_student = db.relationship(
        'Slot',
        foreign_keys='Slot.student_id',
        backref='student_user',
        lazy=True
    )

    # ✅ Tutor’s received feedback (viewonly)
    feedback_received = db.relationship(
        'Feedback',
        secondary='slot',
        primaryjoin='User.id == Slot.tutor_id',
        secondaryjoin='Slot.id == Feedback.session_id',
        viewonly=True
    )

    # ✅ Tutor’s received ratings (no conflict)
    tutor_ratings = db.relationship(
        'Rating',
        foreign_keys='Rating.tutor_id',
        backref='tutor_user',
        lazy=True
    )

    # ✅ Student’s received ratings (no conflict)
    student_ratings = db.relationship(
        'Rating',
        foreign_keys='Rating.student_id',
        backref='student_user',
        lazy=True
    )


# =============================
# 📅 SLOT MODEL
# =============================
class Slot(db.Model):
    __tablename__ = 'slot'

    id = db.Column(db.Integer, primary_key=True)
    tutor_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    date = db.Column(db.String(20), nullable=False)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    subject = db.Column(db.String(100), nullable=True)
    is_booked = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Cascade delete related records
    feedbacks = db.relationship('Feedback', backref='slot', cascade='all, delete-orphan', passive_deletes=True)
    ratings = db.relationship('Rating', backref='slot', cascade='all, delete-orphan', passive_deletes=True)

    tutor = db.relationship('User', foreign_keys=[tutor_id], backref='slots_taught')
    student = db.relationship('User', foreign_keys=[student_id], backref='slots_attended')


# =============================
# ⭐ FEEDBACK MODEL
# =============================
class Feedback(db.Model):
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('slot.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'student' or 'tutor'
    score = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    session = db.relationship('Slot', foreign_keys=[session_id], backref='feedback_list')
    user = db.relationship('User', foreign_keys=[user_id], backref='feedback_given')


# =============================
# 🌟 RATING MODEL
# =============================
class Rating(db.Model):
    __tablename__ = 'rating'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('slot.id', ondelete='CASCADE'), nullable=False)
    tutor_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

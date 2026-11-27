from datetime import datetime, timezone

from flask_login import UserMixin

from .extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True, index=True)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    detections = db.relationship(
        "Detection",
        back_populates="admin",
        cascade="all, delete-orphan",
    )


class Detection(db.Model):
    __tablename__ = "detections"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("admins.id"), nullable=False)
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)
    predicted_label = db.Column(db.Integer, nullable=False)
    predicted_name = db.Column(db.String(50), nullable=False)
    probability = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    admin = db.relationship("Admin", back_populates="detections")


class DatasetEvaluation(db.Model):
    __tablename__ = "dataset_evaluations"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("admins.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    initial_total = db.Column(db.Integer, nullable=False, default=0)
    blank_text = db.Column(db.Integer, nullable=False, default=0)
    duplicate_count = db.Column(db.Integer, nullable=False, default=0)
    after_cleaning = db.Column(db.Integer, nullable=False, default=0)
    tested_total = db.Column(db.Integer, nullable=False, default=0)
    legitimate = db.Column(db.Integer, nullable=False, default=0)
    phishing = db.Column(db.Integer, nullable=False, default=0)
    evaluated = db.Column(db.Integer, nullable=False, default=0)
    accuracy = db.Column(db.Float)
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    f1 = db.Column(db.Float)
    confusion_matrix = db.Column(db.JSON, nullable=False)
    label_counts = db.Column(db.JSON, nullable=False)
    cleaned_label_counts = db.Column(db.JSON)
    samples = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    admin = db.relationship("Admin")

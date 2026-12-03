from datetime import datetime

from flask_login import UserMixin

from extensions import db, login_manager


# ==========================================================
# User Model
# ==========================================================

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(64),
        unique=True,
        nullable=False,
        index=True
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(
        db.String(128),
        nullable=False
    )

    reviewer_id = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # Relationship
    cases = db.relationship(
        "Case",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<User {self.username}>"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==========================================================
# Case Model
# ==========================================================

class Case(db.Model):
    __tablename__ = "cases"

    id = db.Column(db.Integer, primary_key=True)

    case_number = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    # Correct Foreign Key
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    # Relationship back to User
    user = db.relationship(
        "User",
        back_populates="cases"
    )

    source_type = db.Column(db.String(20))
    original_filename = db.Column(db.String(255))

    # Original transcript
    transcript = db.Column(
        db.Text,
        nullable=False
    )

    # AI rewritten text
    sanitized_text = db.Column(db.Text)

    predicted_label = db.Column(db.String(30))

    confidence = db.Column(db.Float)

    model_used = db.Column(db.String(100))

    prob_hate_speech = db.Column(db.Float, default=0)

    prob_offensive = db.Column(db.Float, default=0)

    prob_neutral = db.Column(db.Float, default=0)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    LABEL_META = {

        "hate_speech": {
            "verdict": "Review Required",
            "badge_class": "badge-danger",
        },

        "offensive": {
            "verdict": "Review Recommended",
            "badge_class": "badge-warning",
        },

        "neutral": {
            "verdict": "No Issues Detected",
            "badge_class": "badge-success",
        }

    }

    def verdict(self):
        return self.LABEL_META.get(
            self.predicted_label,
            {}
        ).get(
            "verdict",
            "Unknown"
        )

    def badge_class(self):
        return self.LABEL_META.get(
            self.predicted_label,
            {}
        ).get(
            "badge_class",
            "badge-neutral"
        )

    def review_message(self):

        if self.predicted_label == "hate_speech":
            return (
                "This content may contain hate speech or abusive language. "
                "Please review the content before taking any further action."
            )

        elif self.predicted_label == "offensive":
            return (
                "This content may contain offensive language. "
                "Human review is recommended."
            )

        return (
            "No harmful language was detected in this content."
        )

    def distribution(self):
        return {
            "hate_speech": self.prob_hate_speech,
            "offensive": self.prob_offensive,
            "neutral": self.prob_neutral,
        }

    def __repr__(self):
        return f"<Case {self.case_number} ({self.predicted_label})>"
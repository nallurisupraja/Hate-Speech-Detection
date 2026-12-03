"""
seed.py
-------
Creates one demo reviewer account and a handful of sample cases so the
app has something to show immediately after setup.

Run with:  python seed.py
Demo login: demo@hatespeechdetect.app / DemoPass123
"""

from app import create_app
from extensions import bcrypt, db
from models import Case, User

DEMO_CASES = [
    ("Can you send me the notes from yesterday's lecture", "neutral", 91.4, {"hate_speech": 2.1, "offensive": 6.5, "neutral": 91.4}),
    ("you're such an idiot, nobody wants you here", "offensive", 88.7, {"hate_speech": 8.9, "offensive": 88.7, "neutral": 2.4}),
    ("all immigrants are ruining this country and should just go back where they came from", "hate_speech", 96.2, {"hate_speech": 96.2, "offensive": 3.1, "neutral": 0.7}),
    ("the meeting has been moved to three pm tomorrow afternoon", "neutral", 93.0, {"hate_speech": 1.0, "offensive": 6.0, "neutral": 93.0}),
    ("shut up, you worthless piece of trash", "offensive", 85.1, {"hate_speech": 11.2, "offensive": 85.1, "neutral": 3.7}),
]

app = create_app()

with app.app_context():
    db.create_all()

    if not User.query.filter_by(email="demo@hatespeechdetect.app").first():
        demo = User(
            username="demo_reviewer",
            email="demo@hatespeechdetect.app",
            password_hash=bcrypt.generate_password_hash("DemoPass123").decode("utf-8"),
            reviewer_id="RVW-0001",
        )
        db.session.add(demo)
        db.session.commit()
        print("Created demo user: demo@hatespeechdetect.app / DemoPass123")
    else:
        demo = User.query.filter_by(email="demo@hatespeechdetect.app").first()
        print("Demo user already exists.")

    if demo.cases.count() == 0:
        for i, (text, label, conf, dist) in enumerate(DEMO_CASES):
            case = Case(
                case_number=f"HSD-{i + 1:06d}",
                user_id=demo.id,
                source_type="text",
                transcript=text,
                predicted_label=label,
                confidence=conf,
                model_used=app.classifier.model_name,
                prob_hate_speech=dist["hate_speech"],
                prob_offensive=dist["offensive"],
                prob_neutral=dist["neutral"],
            )
            db.session.add(case)
        db.session.commit()
        print(f"Seeded {len(DEMO_CASES)} demo cases.")
    else:
        print("Demo cases already present.")

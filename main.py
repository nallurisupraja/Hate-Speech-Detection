import json
import math
import os
import tempfile
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta
from utils.text_rewriter import TextRewriter

rewriter = TextRewriter()
GAUGE_RADIUS = 54
GAUGE_CIRCUMFERENCE = 2 * math.pi * GAUGE_RADIUS


def _gauge_offset(confidence_pct: float) -> float:
    """Stroke-dashoffset for an SVG radial gauge at this confidence %."""
    return round(GAUGE_CIRCUMFERENCE * (1 - (confidence_pct or 0) / 100), 2)

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import func

from extensions import db
from forms import ScreeningForm
from models import Case
from utils.transcribe import TranscriptionError, transcribe_audio_file

main_bp = Blueprint("main", __name__)


def _generate_case_number():
    n = Case.query.count() + 1
    while True:
        candidate = f"HSD-{n:06d}"
        if not Case.query.filter_by(case_number=candidate).first():
            return candidate
        n += 1


@main_bp.route("/")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("landing.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    base_query = Case.query.filter_by(user_id=current_user.id)
    total = base_query.count()
    flagged = base_query.filter_by(predicted_label="hate_speech").count()
    offensive = base_query.filter_by(predicted_label="offensive").count()
    cleared = base_query.filter_by(predicted_label="neutral").count()
    recent_cases = base_query.order_by(Case.created_at.desc()).limit(6).all()

    avg_confidence = (
        db.session.query(func.avg(Case.confidence))
        .filter(Case.user_id == current_user.id)
        .scalar()
    )
    avg_confidence = round(avg_confidence, 1) if avg_confidence else 0

    # ---- 14-day trend, bucketed per day per label, for the trend chart ----
    window_days = 14
    since = datetime.utcnow() - timedelta(days=window_days - 1)
    daily_rows = (
        db.session.query(
            func.date(Case.created_at).label("day"),
            Case.predicted_label,
            func.count(Case.id),
        )
        .filter(Case.user_id == current_user.id, Case.created_at >= since)
        .group_by("day", Case.predicted_label)
        .all()
    )

    buckets = OrderedDict()
    for i in range(window_days):
        day = (since + timedelta(days=i)).date().isoformat()
        buckets[day] = {"hate_speech": 0, "offensive": 0, "neutral": 0}

    for day, label, count in daily_rows:
        day_key = str(day)
        if day_key in buckets and label in buckets[day_key]:
            buckets[day_key][label] = count

    trend_chart = {
        "labels": list(buckets.keys()),
        "hate_speech": [v["hate_speech"] for v in buckets.values()],
        "offensive": [v["offensive"] for v in buckets.values()],
        "neutral": [v["neutral"] for v in buckets.values()],
    }
    distribution_chart = {
        "labels": ["Flagged", "Offensive", "Cleared"],
        "values": [flagged, offensive, cleared],
    }

    return render_template(
        "dashboard.html",
        total=total,
        flagged=flagged,
        offensive=offensive,
        cleared=cleared,
        avg_confidence=avg_confidence,
        recent_cases=recent_cases,
        classifier_meta=current_app.classifier.metrics,
        trend_chart=trend_chart,
        distribution_chart=distribution_chart,
    )


@main_bp.route("/screen", methods=["GET", "POST"])
@login_required
def screen():
    form = ScreeningForm()
    result_case = None

    if form.validate_on_submit():
        text_input = (form.transcript_text.data or "").strip()
        audio = form.audio_file.data

        if not text_input and not audio:
            flash("Enter a transcript or attach an audio recording to screen.", "error")
            return render_template("screen.html", form=form, result_case=None)

        source_type = "text"
        original_filename = None
        transcript = text_input

        if audio and audio.filename:
            source_type = "audio"
            original_filename = audio.filename
            ext = audio.filename.rsplit(".", 1)[-1].lower()
            if ext not in current_app.config["ALLOWED_AUDIO_EXTENSIONS"]:
                flash("Unsupported audio format.", "error")
                return render_template("screen.html", form=form, result_case=None)

            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            saved_name = f"{uuid.uuid4().hex}.{ext}"
            saved_path = os.path.join(upload_dir, saved_name)
            audio.save(saved_path)

            try:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    transcript = transcribe_audio_file(saved_path, tmp_dir)
            except TranscriptionError as exc:
                flash(str(exc), "error")
                return render_template("screen.html", form=form, result_case=None)
            finally:
                if os.path.exists(saved_path):
                    os.remove(saved_path)

        if not transcript.strip():
            flash("No speech content was found to screen.", "error")
            return render_template("screen.html", form=form, result_case=None)

        label, confidence, distribution = current_app.classifier.predict_distribution(transcript)
        modified_text = rewriter.rewrite(transcript, label)

        case = Case(
            case_number=_generate_case_number(),
            user_id=current_user.id,
            source_type=source_type,
            original_filename=original_filename,
            transcript=transcript,
            sanitized_text=modified_text,
            predicted_label=label,
            confidence=confidence,
            model_used=current_app.classifier.model_name,
            prob_hate_speech=distribution.get("hate_speech", 0),
            prob_offensive=distribution.get("offensive", 0),
            prob_neutral=distribution.get("neutral", 0),
        )
        db.session.add(case)
        db.session.commit()

        result_case = case
        flash(f"Case {case.case_number} logged — {case.verdict()}.", "success")

    gauge_offset = _gauge_offset(result_case.confidence) if result_case else 0
    return render_template(
        "screen.html",
        form=form,
        result_case=result_case,
        gauge_offset=gauge_offset,
        gauge_circumference=GAUGE_CIRCUMFERENCE,
        gauge_radius=GAUGE_RADIUS,
    )


@main_bp.route("/history")
@login_required
def history():
    label_filter = request.args.get("label", "all")
    query = Case.query.filter_by(user_id=current_user.id)
    if label_filter in ("hate_speech", "offensive", "neutral"):
        query = query.filter_by(predicted_label=label_filter)
    cases = query.order_by(Case.created_at.desc()).all()
    return render_template("history.html", cases=cases, label_filter=label_filter)


@main_bp.route("/case/<case_number>")
@login_required
def case_detail(case_number):
    case = Case.query.filter_by(case_number=case_number, user_id=current_user.id).first_or_404()
    print(f"Case {case.case_number} accessed by user {current_user.id}")
    print(f"Case details: {case.transcript}, {case.sanitized_text}, {case.predicted_label}, {case.confidence}")
    return render_template(
        "case_detail.html",
        case=case,
        distribution_json=json.dumps(case.distribution()),
        gauge_offset=_gauge_offset(case.confidence),
        gauge_circumference=GAUGE_CIRCUMFERENCE,
        gauge_radius=GAUGE_RADIUS,
    )

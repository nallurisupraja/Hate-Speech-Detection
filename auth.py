from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import bcrypt, db
from forms import LoginForm, RegisterForm
from models import User

auth_bp = Blueprint("auth", __name__)


def _generate_reviewer_id():
    n = User.query.count() + 1
    while True:
        candidate = f"RVW-{n:04d}"
        if not User.query.filter_by(reviewer_id=candidate).first():
            return candidate
        n += 1


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("An account with that email already exists.", "error")
            return render_template("register.html", form=form)
        if User.query.filter_by(username=form.username.data).first():
            flash("That username is already taken.", "error")
            return render_template("register.html", form=form)

        password_hash = bcrypt.generate_password_hash(form.password.data).decode("utf-8")
        user = User(
            username=form.username.data,
            email=form.email.data.lower(),
            password_hash=password_hash,
            reviewer_id=_generate_reviewer_id(),
        )
        db.session.add(user)
        db.session.commit()

        flash(f"Account created. Your reviewer ID is {user.reviewer_id}.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and bcrypt.check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash(f"Welcome back, {user.reviewer_id}.", "success")
            return redirect(url_for("main.dashboard"))
        flash("Incorrect email or password.", "error")

    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Signed out.", "info")
    return redirect(url_for("main.landing"))

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm password", validators=[DataRequired(), EqualTo("password")]
    )
    submit = SubmitField("Open account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")


class ScreeningForm(FlaskForm):
    transcript_text = TextAreaField("Transcript text", validators=[Optional(), Length(max=5000)])
    audio_file = FileField(
        "Audio recording",
        validators=[
            Optional(),
            FileAllowed(
                ["wav", "mp3", "m4a", "ogg", "webm", "flac"],
                "Unsupported audio format.",
            ),
        ],
    )
    submit = SubmitField("Run screening")

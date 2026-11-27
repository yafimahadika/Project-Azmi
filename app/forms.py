from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import IntegerField, PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, Regexp


class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Length(max=150),
            Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Format email tidak valid."),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=6, max=128)],
    )
    submit = SubmitField("Login")


class DetectionForm(FlaskForm):
    subject = StringField(
        "Subject",
        validators=[DataRequired(), Length(max=255)],
    )
    body = TextAreaField(
        "Body Email",
        validators=[DataRequired(), Length(max=20000)],
    )
    submit = SubmitField("Deteksi")


class DatasetTestForm(FlaskForm):
    dataset = FileField(
        "File Dataset CSV",
        validators=[
            FileRequired(),
            FileAllowed(["csv"], "File harus berformat CSV."),
        ],
    )
    limit = IntegerField(
        "Batas Baris",
        validators=[Optional(), NumberRange(min=1, max=5000)],
        default=500,
    )
    submit = SubmitField("Uji Dataset")

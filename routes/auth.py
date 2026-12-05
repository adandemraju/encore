"""Registration, login and logout (Phase 3). Tables: user."""
from urllib.parse import urlsplit

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from flask_wtf import FlaskForm
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import BooleanField, PasswordField, SelectField, StringField
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

from constants import US_STATE_CHOICES
from db import query_all, query_one, transaction
from users import get_user_by_id

bp = Blueprint("auth", __name__)


def _strip(value):
    """Trim surrounding spaces; turn empty strings into None (stored as NULL)."""
    if isinstance(value, str):
        value = value.strip()
    return value or None


class RegistrationForm(FlaskForm):
    username = StringField("Username", filters=[_strip], validators=[
        DataRequired(),
        Length(min=3, max=30),
        Regexp(r"^[A-Za-z0-9_]+$", message="Use only letters, numbers and underscores."),
    ], description="3–30 characters: letters, numbers, underscores.")
    email = StringField("Email", filters=[_strip], validators=[
        DataRequired(),
        Length(max=255),
        Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Enter a valid email address."),
    ])
    display_name = StringField("Display name", filters=[_strip], validators=[
        DataRequired(), Length(max=100),
    ])
    password = PasswordField("Password", validators=[
        DataRequired(), Length(min=8, max=128),
    ], description="At least 8 characters.")
    confirm_password = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password", message="Passwords do not match."),
    ])
    home_city = StringField("Home city (optional)", filters=[_strip],
                            validators=[Optional(), Length(max=100)])
    # SelectField rejects any value not in the choices list (server-side), so a
    # tampered request can't store "Narnia". "" means not specified.
    home_state = SelectField("State (optional)", choices=US_STATE_CHOICES, default="")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegistrationForm()
    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data.lower()

        # 1) Friendly duplicate check. (Case-insensitive: the column collation is _ci.)
        taken = query_all(
            "SELECT username, email FROM user WHERE username = %s OR email = %s",
            (username, email),
        )
        for row in taken:
            if row["username"] and row["username"].lower() == username.lower():
                form.username.errors.append("That username is already taken.")
            if row["email"] and row["email"].lower() == email:
                form.email.errors.append("An account with that email already exists.")

        if not taken:
            try:
                with transaction() as cursor:
                    cursor.execute(
                        "INSERT INTO user "
                        "(username, email, password_hash, display_name, home_city, home_state) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        (username, email, generate_password_hash(form.password.data),
                         form.display_name.data, form.home_city.data,
                         form.home_state.data or None),  # "" -> NULL
                    )
                    new_user_id = cursor.lastrowid
            except mysql.connector.IntegrityError as err:
                # 2) Race condition: someone registered the same name/email between
                #    our check and our INSERT. The UNIQUE constraint caught it.
                if err.errno != 1062:  # ER_DUP_ENTRY
                    raise
                flash("That username or email was just taken. Please choose another.", "danger")
            else:
                login_user(get_user_by_id(new_user_id))
                flash(f"Welcome to Encore, {form.display_name.data}!", "success")
                return redirect(url_for("main.home"))

    return render_template("register.html", form=form)


class LoginForm(FlaskForm):
    identifier = StringField("Username or email", filters=[_strip],
                             validators=[DataRequired(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    remember = BooleanField("Keep me logged in")


# Compared against when the username doesn't exist, so a wrong username takes as
# long as a wrong password (response time doesn't reveal which accounts exist).
_DUMMY_HASH = generate_password_hash("not-a-real-password")


def _safe_next_url(target):
    """Only allow redirects to paths on this site (e.g. "/wishlist"), never to
    another domain like "https://evil.com", "//evil.com" or "/\\evil.com"
    (browsers treat a backslash like a forward slash, so "/\\" acts as "//")."""
    if not target or "\\" in target:
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or not target.startswith("/") or target.startswith("//"):
        return None
    return target


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data
        # Usernames can't contain "@" and emails must, so this matches at most one user.
        row = query_one(
            "SELECT user_id, password_hash FROM user WHERE username = %s OR email = %s",
            (identifier, identifier.lower()),
        )
        stored_hash = row["password_hash"] if row and row["password_hash"] else _DUMMY_HASH
        password_ok = check_password_hash(stored_hash, form.password.data)

        # Seeded users have NULL password_hash, so they can never log in.
        if row and row["password_hash"] and password_ok:
            user = get_user_by_id(row["user_id"])
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.display_name}!", "success")
            return redirect(_safe_next_url(request.args.get("next")) or url_for("main.home"))

        # Same message whether the username or the password was wrong.
        flash("Invalid username or password.", "danger")

    return render_template("login.html", form=form)


@bp.route("/logout", methods=["POST"])
def logout():
    # POST + CSRF token so other sites cannot log users out with a link/image.
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))

"""Registration, login and logout (Phase 3). Tables: user."""
from flask import Blueprint, render_template

bp = Blueprint("auth", __name__)


@bp.route("/register")
def register():
    return render_template("coming_soon.html", page_title="Register")


@bp.route("/login")
def login():
    return render_template("coming_soon.html", page_title="Log in")

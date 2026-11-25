"""Attended concerts: log, review, rank, remove. Tables: attended, event."""
from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("attendance", __name__)


@bp.route("/my-concerts")
@login_required  # logged-out visitors are sent to /login?next=/my-concerts
def my_concerts():
    return render_template("coming_soon.html", page_title="My Concerts")

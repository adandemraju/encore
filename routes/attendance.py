"""Attended concerts: log, review, rank, remove. Tables: attended, event."""
from flask import Blueprint, render_template

bp = Blueprint("attendance", __name__)


@bp.route("/my-concerts")
def my_concerts():
    return render_template("coming_soon.html", page_title="My Concerts")

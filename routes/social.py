"""Profiles, follow/unfollow, followers/following, shared concerts.
Tables: user, follows, attended.
"""
from flask import Blueprint, render_template

bp = Blueprint("social", __name__)


@bp.route("/users/<int:user_id>")
def profile(user_id):
    return render_template("coming_soon.html", page_title=f"Profile #{user_id}")

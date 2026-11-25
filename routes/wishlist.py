"""Wishlist: add, view, remove. Tables: wishlist, event."""
from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint("wishlist", __name__)


@bp.route("/wishlist")
@login_required  # logged-out visitors are sent to /login?next=/wishlist
def wishlist():
    return render_template("coming_soon.html", page_title="Wishlist")

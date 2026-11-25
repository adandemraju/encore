"""Wishlist: add, view, remove. Tables: wishlist, event."""
from flask import Blueprint, render_template

bp = Blueprint("wishlist", __name__)


@bp.route("/wishlist")
def wishlist():
    return render_template("coming_soon.html", page_title="Wishlist")

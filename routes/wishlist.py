"""Wishlist: add, view, remove. Tables: wishlist, event (+ artist, venue for display).

Every query uses current_user.id from the session, never a user_id from the form,
so users can only ever see or change their own wishlist.
"""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from db import execute, query_all, query_one

bp = Blueprint("wishlist", __name__)


@bp.route("/wishlist")
@login_required
def wishlist():
    # Milestone 2: "View a user's wishlist" (JOIN event, artist, venue).
    items = query_all(
        """
        SELECT event.event_id, event.event_date, event.tour_name, event.ticket_price_usd,
               artist.name AS artist_name, venue.name AS venue_name, venue.city,
               wishlist.added_at,
               event.event_date > NOW() AS is_upcoming
        FROM wishlist
        JOIN event  ON wishlist.event_id = event.event_id
        JOIN artist ON event.artist_id   = artist.artist_id
        JOIN venue  ON event.venue_id    = venue.venue_id
        WHERE wishlist.user_id = %s
        ORDER BY event.event_date
        """,
        (current_user.id,),
    )
    return render_template("wishlist.html", items=items)


@bp.route("/wishlist/<int:event_id>/add", methods=["POST"])
@login_required
def add(event_id):
    # Milestone 2: "Add a concert to a wishlist".
    # INSERT ... SELECT inserts only if the event exists AND is upcoming (rule 4),
    # checked by the database in the same statement as the insert.
    try:
        added = execute(
            "INSERT INTO wishlist (user_id, event_id) "
            "SELECT %s, event_id FROM event WHERE event_id = %s AND event_date > NOW()",
            (current_user.id, event_id),
        )
    except mysql.connector.IntegrityError as err:
        if err.errno != 1062:  # duplicate (user_id, event_id) primary key
            raise
        flash("That concert is already on your wishlist.", "info")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))

    if added:
        flash("Added to your wishlist.", "success")
    elif query_one("SELECT 1 AS yes FROM event WHERE event_id = %s", (event_id,)) is None:
        abort(404)
    else:
        flash("Only upcoming concerts can be added to a wishlist.", "warning")
    return redirect(url_for("concerts.concert_detail", event_id=event_id))


@bp.route("/wishlist/<int:event_id>/remove", methods=["POST"])
@login_required
def remove(event_id):
    # Milestone 2: "Remove a concert from a wishlist". The WHERE includes the
    # logged-in user's id, so it can only ever delete their own row.
    removed = execute(
        "DELETE FROM wishlist WHERE user_id = %s AND event_id = %s",
        (current_user.id, event_id),
    )
    if removed:
        flash("Removed from your wishlist.", "info")
    else:
        flash("That concert wasn't on your wishlist.", "warning")
    return redirect(url_for("wishlist.wishlist"))

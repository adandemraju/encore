from flask import Blueprint, render_template, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError

from db import query_all

bp = Blueprint("main", __name__)

FEED_LIMIT = 30

# Activity feed: one row per "post". attended and wishlist have different columns,
# so each side of the UNION ALL selects the same shape (NULLs where a column
# doesn't apply). The outer query joins the shared names in once.
_FEED_SQL = """
    SELECT activity.kind, activity.happened_at, activity.rank_position, activity.notes,
           user.user_id, user.username, user.display_name,
           event.event_id, event.event_date, event.tour_name,
           artist.artist_id, artist.name AS artist_name,
           venue.name AS venue_name, venue.city
    FROM (
        SELECT 'attended' AS kind, user_id, event_id,
               created_at AS happened_at, rank_position, notes
        FROM attended
        UNION ALL
        SELECT 'wishlist' AS kind, user_id, event_id,
               added_at AS happened_at, NULL AS rank_position, NULL AS notes
        FROM wishlist
    ) AS activity
    JOIN user   ON activity.user_id  = user.user_id
    JOIN event  ON activity.event_id = event.event_id
    JOIN artist ON event.artist_id   = artist.artist_id
    JOIN venue  ON event.venue_id    = venue.venue_id
    {where}
    ORDER BY activity.happened_at DESC, activity.user_id, activity.event_id
    LIMIT %s
"""


def get_feed(follower_id=None):
    """Recent activity. With follower_id: only people that user follows."""
    if follower_id is None:
        return query_all(_FEED_SQL.format(where=""), (FEED_LIMIT,))
    where = "WHERE activity.user_id IN (SELECT followee_id FROM follows WHERE follower_id = %s)"
    return query_all(_FEED_SQL.format(where=where), (follower_id, FEED_LIMIT))


@bp.route("/")
def home():
    if not current_user.is_authenticated:
        return render_template("index.html", feed=get_feed(), tab="everyone")

    # Allowlisted tab value; anything else falls back to "following".
    tab = "everyone" if request.args.get("tab") == "everyone" else "following"
    feed = get_feed(None if tab == "everyone" else current_user.id)
    return render_template("index.html", feed=feed, tab=tab)


# ---- Site-wide error pages (app_errorhandler applies to every blueprint) ----

@bp.app_errorhandler(400)
@bp.app_errorhandler(CSRFError)
def bad_request(e):
    return render_template(
        "error.html", code=400, heading="Bad request",
        message="Your form expired or was invalid. Please go back and try again.",
    ), 400


@bp.app_errorhandler(403)
def forbidden(e):
    return render_template(
        "error.html", code=403, heading="Not allowed",
        message="You don't have permission to do that.",
    ), 403


@bp.app_errorhandler(404)
def not_found(e):
    return render_template(
        "error.html", code=404, heading="Page not found",
        message="We couldn't find what you were looking for.",
    ), 404


@bp.app_errorhandler(500)
def server_error(e):
    # Details go to the server log only; the user sees a generic message.
    return render_template(
        "error.html", code=500, heading="Something went wrong",
        message="An unexpected error occurred. Please try again.",
    ), 500

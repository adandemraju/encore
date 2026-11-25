"""Discover concerts, search/filter/sort, artists, venues, setlists, popularity.
Tables: event, artist, venue, artist_genre, band, solo_artist, setlist_song.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, render_template, request
from flask_login import current_user

from db import query_all, query_one

bp = Blueprint("concerts", __name__)

# Sort options shown in the dropdown -> the ORDER BY text they map to.
# Column names / ASC / DESC cannot be %s parameters, so ONLY these fixed strings
# ever reach the SQL. Any other ?sort= value falls back to the default.
SORT_OPTIONS = {
    "date_asc":   ("Date (oldest first)",  "event.event_date ASC"),
    "date_desc":  ("Date (newest first)",  "event.event_date DESC"),
    "price_asc":  ("Price (low to high)",  "event.ticket_price_usd ASC"),
    "price_desc": ("Price (high to low)",  "event.ticket_price_usd DESC"),
}
DEFAULT_SORT = "date_desc"


def _like_pattern(text):
    """Turn user text into a LIKE pattern that matches it literally anywhere.
    Escapes LIKE wildcards so searching "50%" doesn't match everything."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _parse_max_price(raw):
    """Return a non-negative Decimal, None if blank, or raise ValueError."""
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError
    if not value.is_finite() or value < 0 or value > 100000:
        raise ValueError
    return value


@bp.route("/artists")
def artists():
    return query_all("SELECT artist_id, name, mbid FROM artist ORDER BY artist_id")


@bp.route("/concerts")
def concert_list():
    # ---- Read and validate the filter form (GET parameters) ----
    q = request.args.get("q", "").strip()[:100]
    city = request.args.get("city", "").strip()
    genre = request.args.get("genre", "").strip()
    sort = request.args.get("sort", DEFAULT_SORT)
    if sort not in SORT_OPTIONS:
        sort = DEFAULT_SORT
    raw_price = request.args.get("max_price", "").strip()
    try:
        max_price = _parse_max_price(raw_price)
    except ValueError:
        max_price, raw_price = None, ""
        flash("Max price must be a number of 0 or more. That filter was ignored.", "warning")

    # ---- Build the query: fixed SQL pieces + %s parameters for every user value ----
    sql = """
        SELECT event.event_id, event.event_date, event.tour_name, event.ticket_price_usd,
               artist.name AS artist_name, venue.name AS venue_name, venue.city
        FROM event
        JOIN artist ON event.artist_id = artist.artist_id
        JOIN venue  ON event.venue_id  = venue.venue_id
    """
    where, params = [], []

    if genre:
        # (artist_id, genre) is the PK of artist_genre, so filtering on one genre
        # returns at most one row per event: no duplicates.
        sql += " JOIN artist_genre ON artist.artist_id = artist_genre.artist_id"
        where.append("artist_genre.genre = %s")
        params.append(genre)
    if q:
        where.append("artist.name LIKE %s")
        params.append(_like_pattern(q))
    if city:
        where.append("venue.city = %s")
        params.append(city)
    if max_price is not None:
        where.append("event.ticket_price_usd <= %s")
        params.append(max_price)

    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" ORDER BY {SORT_OPTIONS[sort][1]}, event.event_id"

    concerts = query_all(sql, tuple(params))

    # Dropdown options come from the data itself.
    cities = [r["city"] for r in query_all(
        "SELECT DISTINCT city FROM venue WHERE city IS NOT NULL ORDER BY city")]
    genres = [r["genre"] for r in query_all(
        "SELECT DISTINCT genre FROM artist_genre ORDER BY genre")]

    return render_template(
        "concerts.html",  # see concert_detail below for a single event
        concerts=concerts, cities=cities, genres=genres,
        sort_options=SORT_OPTIONS, now=datetime.now(),
        filters={"q": q, "city": city, "genre": genre, "sort": sort, "max_price": raw_price},
        any_filter=bool(q or city or genre or max_price is not None),
    )


@bp.route("/concerts/<int:event_id>")
def concert_detail(event_id):
    # One event with its artist and venue. LEFT JOIN band / solo_artist: an artist
    # is in exactly one of them (business rule 7), so one side is always NULL.
    concert = query_one(
        """
        SELECT event.event_id, event.event_date, event.tour_name, event.ticket_price_usd,
               artist.artist_id, artist.name AS artist_name,
               band.formed_year, solo_artist.birth_year,
               venue.name AS venue_name, venue.street_address, venue.city,
               venue.state, venue.zip_code, venue.capacity
        FROM event
        JOIN artist ON event.artist_id = artist.artist_id
        JOIN venue  ON event.venue_id  = venue.venue_id
        LEFT JOIN band        ON artist.artist_id = band.artist_id
        LEFT JOIN solo_artist ON artist.artist_id = solo_artist.artist_id
        WHERE event.event_id = %s
        """,
        (event_id,),
    )
    if concert is None:
        abort(404)

    genres = [r["genre"] for r in query_all(
        "SELECT genre FROM artist_genre WHERE artist_id = %s ORDER BY genre",
        (concert["artist_id"],),
    )]

    # Milestone 2: "View a concert setlist", ordered by position.
    setlist = query_all(
        "SELECT position, song_title, is_encore FROM setlist_song "
        "WHERE event_id = %s ORDER BY position",
        (event_id,),
    )

    # Is this concert on the logged-in user's wishlist? (decides which button to show)
    on_wishlist = current_user.is_authenticated and query_one(
        "SELECT 1 AS yes FROM wishlist WHERE user_id = %s AND event_id = %s",
        (current_user.id, event_id),
    ) is not None

    # Has the logged-in user logged this concert? If so, at what rank?
    attended = current_user.is_authenticated and query_one(
        "SELECT rank_position FROM attended WHERE user_id = %s AND event_id = %s",
        (current_user.id, event_id),
    )

    return render_template(
        "concert_detail.html",
        concert=concert, genres=genres,
        main_set=[s for s in setlist if not s["is_encore"]],
        encore=[s for s in setlist if s["is_encore"]],
        is_upcoming=bool(concert["event_date"] and concert["event_date"] > datetime.now()),
        on_wishlist=on_wishlist,
        attended_rank=attended["rank_position"] if attended else None,
    )

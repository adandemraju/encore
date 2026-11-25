"""Discover concerts, search/filter/sort, artists, venues, setlists, popularity.
Tables: event, artist, venue, artist_genre, band, solo_artist, setlist_song.
"""
from flask import Blueprint, render_template

from db import query_all

bp = Blueprint("concerts", __name__)


@bp.route("/artists")
def artists():
    return query_all("SELECT artist_id, name, mbid FROM artist ORDER BY artist_id")


@bp.route("/concerts")
def concert_list():
    return render_template("coming_soon.html", page_title="Concerts")

"""User-submitted concerts. Tables: artist, band, solo_artist, artist_genre, venue,
event, setlist_song.

Any logged-in user can add a concert that isn't in the catalogue, optionally creating
a new artist and/or venue and entering the setlist. Everything is inserted in ONE
transaction, so a failure leaves no half-created artist/venue behind.

Ownership: event.created_by = the user who added it (NULL = catalogue concert,
read-only in the app). The creator may edit or delete it, but only in ways that
cannot break other users' data (rule 6, shared entities):
  - tour name, price and setlist: editable any time;
  - artist, venue and date: locked once ANOTHER user has logged or wishlisted it
    (moving the date could put their "attended" row on a future show, rule 4);
  - delete: only while no other user has logged or wishlisted it. The FKs are
    NO ACTION, so MySQL itself refuses (errno 1217/1451) if someone logs it meanwhile.

Business rules enforced here:
  1  one artist + venue + date = one event  -> duplicate check + uq_event_artist_venue_date
  7  artist is a band OR solo, never both    -> exactly one subtype INSERT
  8  user-added artists have no MBID         -> mbid NULL (allowed by uq_artist_mbid)
  9  venues are US                           -> state dropdown, 5-digit ZIP, 10-digit phone
 10  setlist positions start at 1            -> enumerate(start=1), is_encore after "Encore"
"""
import re
from datetime import date

import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import (DateField, DecimalField, IntegerField, RadioField, SelectField,
                     StringField, TextAreaField)
from wtforms.validators import InputRequired, Length, NumberRange, Optional

from constants import US_STATE_CHOICES
from db import query_all, query_one, transaction

bp = Blueprint("add_concert", __name__)

NEW = "new"          # dropdown value meaning "create a new artist/venue"
MAX_SONGS = 80
MAX_GENRES = 5


def _strip(value):
    if isinstance(value, str):
        value = value.strip()
    return value or None


class AddConcertForm(FlaskForm):
    # ---- Artist: existing or new ----
    artist_choice = SelectField("Artist", choices=[])
    new_artist_name = StringField("New artist name", filters=[_strip], validators=[Optional(), Length(max=255)])
    artist_type = RadioField("Type", choices=[("band", "Band"), ("solo", "Solo artist")], default="band")
    artist_year = IntegerField("Year formed / born (optional)", validators=[Optional(), NumberRange(1900, date.today().year)])
    genres = StringField("Genres (optional, comma-separated)", filters=[_strip],
                         validators=[Optional(), Length(max=300)], description="e.g. indie rock, pop")

    # ---- Venue: existing or new (US only, rule 9) ----
    venue_choice = SelectField("Venue", choices=[])
    new_venue_name = StringField("New venue name", filters=[_strip], validators=[Optional(), Length(max=255)])
    street_address = StringField("Street address (optional)", filters=[_strip], validators=[Optional(), Length(max=255)])
    city = StringField("City", filters=[_strip], validators=[Optional(), Length(max=255)])
    state = SelectField("State", choices=US_STATE_CHOICES, default="")
    zip_code = StringField("ZIP (optional)", filters=[_strip], validators=[Optional(), Length(max=10)])
    phone = StringField("Phone (optional)", filters=[_strip], validators=[Optional(), Length(max=20)])
    capacity = IntegerField("Capacity (optional)", validators=[Optional(), NumberRange(1, 200000)])

    # ---- The concert itself ----
    event_date = DateField("Date", validators=[InputRequired(message="Enter the date of the show.")])
    tour_name = StringField("Tour name (optional)", filters=[_strip], validators=[Optional(), Length(max=255)])
    ticket_price = DecimalField("Ticket price USD (optional)", places=2,
                                validators=[Optional(), NumberRange(0, 100000)])
    setlist = TextAreaField("Setlist (optional)", filters=[_strip], validators=[Optional(), Length(max=20000)],
                            description='One song per line. Put a line that says "Encore" before the encore songs.')

    def validate(self, extra_validators=None):
        """Field rules that depend on other fields (new artist vs existing, etc.)."""
        ok = super().validate(extra_validators)

        # The placeholder option ("") is a valid SelectField choice, so require a real pick.
        for field, label in ((self.artist_choice, "an artist"), (self.venue_choice, "a venue")):
            if not field.data:
                field.errors.append(f"Choose {label}, or pick \"+ New…\".")
                ok = False

        if self.artist_choice.data == NEW:
            if not self.new_artist_name.data:
                self.new_artist_name.errors.append("Enter the artist's name.")
                ok = False
            elif query_one("SELECT artist_id FROM artist WHERE name = %s", (self.new_artist_name.data,)):
                self.new_artist_name.errors.append("That artist already exists. Pick it from the list.")
                ok = False
            if self.artist_type.data not in ("band", "solo"):
                self.artist_type.errors.append("Choose band or solo artist.")
                ok = False
            if len(parse_genres(self.genres.data)) > MAX_GENRES:
                self.genres.errors.append(f"At most {MAX_GENRES} genres.")
                ok = False

        if self.venue_choice.data == NEW:
            for field, label in ((self.new_venue_name, "venue name"), (self.city, "city")):
                if not field.data:
                    field.errors.append(f"Enter the {label}.")
                    ok = False
            if not self.state.data:
                self.state.errors.append("Choose a state (venues must be in the US).")
                ok = False
            if self.zip_code.data and not re.fullmatch(r"\d{5}", self.zip_code.data):
                self.zip_code.errors.append("ZIP must be 5 digits.")
                ok = False
            if self.phone.data and len(re.sub(r"\D", "", self.phone.data)) != 10:
                self.phone.errors.append("Phone must have 10 digits.")
                ok = False
            if ok and query_one("SELECT venue_id FROM venue WHERE name = %s AND city = %s",
                                (self.new_venue_name.data, self.city.data)):
                self.new_venue_name.errors.append("That venue already exists. Pick it from the list.")
                ok = False

        if self.event_date.data and not (date(1950, 1, 1) <= self.event_date.data <= date(date.today().year + 3, 12, 31)):
            self.event_date.errors.append("Enter a date between 1950 and three years from now.")
            ok = False
        if len(parse_setlist(self.setlist.data)) > MAX_SONGS:
            self.setlist.errors.append(f"At most {MAX_SONGS} songs.")
            ok = False
        if any(len(title) > 255 for title, _ in parse_setlist(self.setlist.data)):
            self.setlist.errors.append("Song titles must be 255 characters or fewer.")
            ok = False
        return ok


def parse_genres(text):
    """'Pop, indie rock, pop' -> ['pop', 'indie rock'] (lowercase, de-duplicated:
    genre is part of artist_genre's primary key)."""
    seen = []
    for g in (text or "").split(","):
        g = " ".join(g.split()).lower()[:255]
        if g and g not in seen:
            seen.append(g)
    return seen


def parse_setlist(text):
    """Textarea -> [(title, is_encore)]. Lines after an 'Encore' line are encores."""
    songs, encore = [], False
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.strip(" :-").lower() == "encore":
            encore = True
            continue
        songs.append((line, encore))
    return songs


def _load_choices(form):
    artists = query_all("SELECT artist_id, name FROM artist ORDER BY name")
    venues = query_all("SELECT venue_id, name, city, state FROM venue ORDER BY name, city")
    form.artist_choice.choices = ([("", "Choose an artist…")]
                                  + [(str(a["artist_id"]), a["name"]) for a in artists]
                                  + [(NEW, "+ New artist…")])
    form.venue_choice.choices = ([("", "Choose a venue…")]
                                 + [(str(v["venue_id"]), f'{v["name"]} — {v["city"]}, {v["state"]}') for v in venues]
                                 + [(NEW, "+ New venue…")])


def _find_existing_event(artist_id, venue_id, event_date):
    # Rule 1: same artist, venue and calendar day = the same concert.
    return query_one(
        "SELECT event_id FROM event WHERE artist_id = %s AND venue_id = %s AND DATE(event_date) = %s",
        (artist_id, venue_id, event_date))


@bp.route("/concerts/new", methods=["GET", "POST"])
@login_required
def new():
    form = AddConcertForm()
    _load_choices(form)

    if form.validate_on_submit():
        # Existing artist + existing venue: the concert may already be in the catalogue.
        if form.artist_choice.data != NEW and form.venue_choice.data != NEW:
            existing = _find_existing_event(int(form.artist_choice.data), int(form.venue_choice.data),
                                            form.event_date.data)
            if existing:
                flash("That concert is already on Encore, so here it is.", "info")
                return redirect(url_for("concerts.concert_detail", event_id=existing["event_id"]))

        try:
            with transaction() as cursor:
                # ---- Artist (+ band/solo subtype + genres) ----
                if form.artist_choice.data == NEW:
                    cursor.execute("INSERT INTO artist (name, mbid) VALUES (%s, NULL)",
                                   (form.new_artist_name.data,))
                    artist_id = cursor.lastrowid
                    if form.artist_type.data == "band":
                        cursor.execute("INSERT INTO band (artist_id, formed_year) VALUES (%s, %s)",
                                       (artist_id, form.artist_year.data))
                    else:
                        cursor.execute("INSERT INTO solo_artist (artist_id, birth_year) VALUES (%s, %s)",
                                       (artist_id, form.artist_year.data))
                    for genre in parse_genres(form.genres.data):
                        cursor.execute("INSERT INTO artist_genre (artist_id, genre) VALUES (%s, %s)",
                                       (artist_id, genre))
                else:
                    artist_id = int(form.artist_choice.data)

                # ---- Venue ----
                if form.venue_choice.data == NEW:
                    phone = re.sub(r"\D", "", form.phone.data) if form.phone.data else None
                    cursor.execute(
                        "INSERT INTO venue (name, phone, capacity, street_address, city, state, zip_code) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (form.new_venue_name.data, phone, form.capacity.data, form.street_address.data,
                         form.city.data, form.state.data, form.zip_code.data))
                    venue_id = cursor.lastrowid
                else:
                    venue_id = int(form.venue_choice.data)

                # ---- Event. The SELECT only yields a row if the artist and venue exist,
                # so a tampered dropdown value inserts nothing instead of failing on the FK.
                cursor.execute(
                    "INSERT INTO event (event_date, tour_name, ticket_price_usd, artist_id, venue_id, created_by) "
                    "SELECT %s, %s, %s, artist.artist_id, venue.venue_id, %s "
                    "FROM artist JOIN venue ON venue.venue_id = %s WHERE artist.artist_id = %s",
                    (form.event_date.data, form.tour_name.data, form.ticket_price.data, current_user.id,
                     venue_id, artist_id))
                if cursor.rowcount != 1:
                    raise LookupError("artist or venue not found")
                event_id = cursor.lastrowid

                # ---- Setlist (rule 10: positions 1..N) ----
                for position, (title, is_encore) in enumerate(parse_setlist(form.setlist.data), start=1):
                    cursor.execute(
                        "INSERT INTO setlist_song (event_id, position, song_title, is_encore) "
                        "VALUES (%s, %s, %s, %s)",
                        (event_id, position, title, is_encore))

                # Past or upcoming by the database clock: the same NOW() the attended and
                # wishlist INSERTs check, so the page we send them to accepts this concert.
                cursor.execute("SELECT event_date <= NOW() AS is_past FROM event WHERE event_id = %s",
                               (event_id,))
                is_past = cursor.fetchone()["is_past"]
        except LookupError:
            flash("Please choose an artist and venue from the lists.", "danger")
            return render_template("add_concert.html", form=form), 400
        except mysql.connector.IntegrityError as err:
            if err.errno != 1062:
                raise
            # Someone added the same concert at the same moment (uq_event_artist_venue_date).
            flash("That concert was just added by someone else.", "info")
            return redirect(url_for("concerts.concert_list"))

        if is_past:
            flash("Concert added! Were you there? Log it and pick its rank.", "success")
            return redirect(url_for("attendance.log", event_id=event_id))
        flash("Concert added! Add it to your wishlist if you want to go.", "success")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))

    return render_template("add_concert.html", form=form)


# ============================ Edit / delete (creator only) ============================

class EditConcertForm(FlaskForm):
    # Existing artists/venues only; creating new ones happens on the add page.
    artist_choice = SelectField("Artist", choices=[])
    venue_choice = SelectField("Venue", choices=[])
    event_date = DateField("Date", validators=[InputRequired(message="Enter the date of the show.")])
    tour_name = StringField("Tour name (optional)", filters=[_strip], validators=[Optional(), Length(max=255)])
    ticket_price = DecimalField("Ticket price USD (optional)", places=2,
                                validators=[Optional(), NumberRange(0, 100000)])
    setlist = TextAreaField("Setlist (optional)", filters=[_strip], validators=[Optional(), Length(max=20000)],
                            description='One song per line. Put a line that says "Encore" before the encore songs.')

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators)
        if self.event_date.data and not (date(1950, 1, 1) <= self.event_date.data <= date(date.today().year + 3, 12, 31)):
            self.event_date.errors.append("Enter a date between 1950 and three years from now.")
            ok = False
        songs = parse_setlist(self.setlist.data)
        if len(songs) > MAX_SONGS or any(len(title) > 255 for title, _ in songs):
            self.setlist.errors.append(f"At most {MAX_SONGS} songs, each 255 characters or fewer.")
            ok = False
        return ok


def _owned_concert_or_abort(event_id):
    """The event, if the logged-in user created it. 404 if missing, 403 if not theirs
    (catalogue concerts have created_by NULL, so they are never 'theirs')."""
    concert = query_one(
        "SELECT event_id, event_date, tour_name, ticket_price_usd, artist_id, venue_id, created_by "
        "FROM event WHERE event_id = %s", (event_id,))
    if concert is None:
        abort(404)
    if concert["created_by"] != current_user.id:
        abort(403)
    return concert


def other_fans(cursor_or_none, event_id, owner_id):
    """How many OTHER users have logged or wishlisted this concert."""
    sql = ("SELECT (SELECT COUNT(*) FROM attended WHERE event_id = %s AND user_id <> %s) "
           "     + (SELECT COUNT(*) FROM wishlist WHERE event_id = %s AND user_id <> %s) AS n")
    params = (event_id, owner_id, event_id, owner_id)
    if cursor_or_none is None:
        return query_one(sql, params)["n"]
    cursor_or_none.execute(sql, params)
    return cursor_or_none.fetchone()["n"]


def _setlist_text(event_id):
    """setlist_song rows -> textarea text, with an 'Encore' line before encore songs."""
    lines, in_encore = [], False
    for s in query_all("SELECT song_title, is_encore FROM setlist_song WHERE event_id = %s ORDER BY position",
                       (event_id,)):
        if s["is_encore"] and not in_encore:
            lines.append("Encore")
            in_encore = True
        lines.append(s["song_title"])
    return "\n".join(lines)


class EditRefused(Exception):
    """Raised inside the transaction to roll back with a message for the user."""


@bp.route("/concerts/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit(event_id):
    concert = _owned_concert_or_abort(event_id)
    locked = other_fans(None, event_id, current_user.id) > 0

    form = EditConcertForm(data={
        "artist_choice": str(concert["artist_id"]), "venue_choice": str(concert["venue_id"]),
        "event_date": concert["event_date"].date() if concert["event_date"] else None,
        "tour_name": concert["tour_name"], "ticket_price": concert["ticket_price_usd"],
        "setlist": _setlist_text(event_id),
    })
    _load_choices(form)
    # Edit only re-points to existing artists/venues, so drop the "+ New…" options and the
    # "Choose…" placeholders (the form starts on the current pick). With "" no longer a
    # choice, the SelectField rejects it as "Not a valid choice" instead of saving artist 0.
    form.artist_choice.choices = [c for c in form.artist_choice.choices if c[0] not in (NEW, "")]
    form.venue_choice.choices = [c for c in form.venue_choice.choices if c[0] not in (NEW, "")]

    if form.validate_on_submit():
        new_artist, new_venue, new_date = int(form.artist_choice.data), int(form.venue_choice.data), form.event_date.data
        try:
            with transaction() as cursor:
                # Lock the event row. While we hold it, other users cannot add attended /
                # wishlist rows for it (InnoDB checks the parent row of a new FK child).
                cursor.execute("SELECT artist_id, venue_id, DATE(event_date) AS day FROM event "
                               "WHERE event_id = %s AND created_by = %s FOR UPDATE",
                               (event_id, current_user.id))
                current = cursor.fetchone()
                if current is None:
                    raise EditRefused("That concert no longer exists or isn't yours.")

                core_changed = (new_artist, new_venue, new_date) != (current["artist_id"], current["venue_id"], current["day"])
                if core_changed:
                    # Re-check under the lock: the GET page may be out of date.
                    if other_fans(cursor, event_id, current_user.id) > 0:
                        raise EditRefused("Other fans have logged or wishlisted this concert, so its "
                                          "artist, venue and date are locked. You can still edit the tour, price and setlist.")
                    # Rule 4 for the creator's own rows: don't flip past <-> upcoming under them.
                    # Database clock, matching the attended/wishlist INSERTs (rule 4).
                    cursor.execute("SELECT CAST(%s AS DATETIME) <= NOW() AS is_past", (new_date,))
                    is_past = cursor.fetchone()["is_past"]
                    cursor.execute("SELECT (SELECT COUNT(*) FROM attended WHERE event_id = %s) AS att, "
                                   "       (SELECT COUNT(*) FROM wishlist WHERE event_id = %s) AS wl",
                                   (event_id, event_id))
                    mine = cursor.fetchone()
                    if mine["att"] and not is_past:
                        raise EditRefused("You've logged this concert as attended, so it can't move to a future date. "
                                          "Remove it from My Concerts first.")
                    if mine["wl"] and is_past:
                        raise EditRefused("This concert is on your wishlist, so it can't move to a past date. "
                                          "Remove it from your wishlist first.")
                    # Rule 1: no second event with the same artist, venue and day.
                    cursor.execute("SELECT event_id FROM event WHERE artist_id = %s AND venue_id = %s "
                                   "AND DATE(event_date) = %s AND event_id <> %s",
                                   (new_artist, new_venue, new_date, event_id))
                    if cursor.fetchone():
                        raise EditRefused("Another concert already has that artist, venue and date.")

                # Ownership is in the WHERE clause as well as the check above.
                cursor.execute(
                    "UPDATE event SET artist_id = %s, venue_id = %s, event_date = %s, tour_name = %s, "
                    "ticket_price_usd = %s WHERE event_id = %s AND created_by = %s",
                    (new_artist if core_changed else current["artist_id"],
                     new_venue if core_changed else current["venue_id"],
                     new_date if core_changed else concert["event_date"],
                     form.tour_name.data, form.ticket_price.data, event_id, current_user.id))

                # Replace the setlist (positions restart at 1, rule 10).
                cursor.execute("DELETE FROM setlist_song WHERE event_id = %s", (event_id,))
                for position, (title, is_encore) in enumerate(parse_setlist(form.setlist.data), start=1):
                    cursor.execute("INSERT INTO setlist_song (event_id, position, song_title, is_encore) "
                                   "VALUES (%s, %s, %s, %s)", (event_id, position, title, is_encore))
        except EditRefused as refusal:
            flash(str(refusal), "warning")
            return render_template("edit_concert.html", form=form, concert=concert, locked=locked)
        except mysql.connector.IntegrityError as err:
            if err.errno != 1062:
                raise
            flash("Another concert already has that artist, venue and date.", "warning")
            return render_template("edit_concert.html", form=form, concert=concert, locked=locked)

        flash("Concert updated.", "success")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))

    return render_template("edit_concert.html", form=form, concert=concert, locked=locked)


@bp.route("/concerts/<int:event_id>/delete", methods=["POST"])
@login_required
def delete(event_id):
    _owned_concert_or_abort(event_id)
    try:
        with transaction() as cursor:
            cursor.execute("SELECT event_id FROM event WHERE event_id = %s AND created_by = %s FOR UPDATE",
                           (event_id, current_user.id))
            if cursor.fetchone() is None:
                raise EditRefused("That concert no longer exists or isn't yours.")
            if other_fans(cursor, event_id, current_user.id) > 0:
                raise EditRefused("Other fans have logged or wishlisted this concert, so it can't be deleted.")

            # The creator's own rows go too. Close the gap in their ranking (rule 3),
            # locking their rows first as the attendance code does.
            cursor.execute("SELECT rank_position FROM attended WHERE user_id = %s FOR UPDATE", (current_user.id,))
            cursor.fetchall()  # the rows are only locked, but the result must still be read
            cursor.execute("SELECT rank_position FROM attended WHERE user_id = %s AND event_id = %s",
                           (current_user.id, event_id))
            mine = cursor.fetchone()
            cursor.execute("DELETE FROM attended WHERE user_id = %s AND event_id = %s", (current_user.id, event_id))
            if mine:
                cursor.execute("UPDATE attended SET rank_position = rank_position - 1 "
                               "WHERE user_id = %s AND rank_position > %s",
                               (current_user.id, mine["rank_position"]))
            cursor.execute("DELETE FROM wishlist WHERE user_id = %s AND event_id = %s", (current_user.id, event_id))
            cursor.execute("DELETE FROM setlist_song WHERE event_id = %s", (event_id,))
            # If anyone else still references the event, the NO ACTION FKs make this fail (1217/1451).
            cursor.execute("DELETE FROM event WHERE event_id = %s AND created_by = %s", (event_id, current_user.id))
    except EditRefused as refusal:
        flash(str(refusal), "warning")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))
    except mysql.connector.IntegrityError as err:
        if err.errno not in (1217, 1451):   # "row is still referenced" (attended / wishlist / setlist)
            raise
        flash("Other fans have logged or wishlisted this concert, so it can't be deleted.", "warning")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))

    flash("Concert deleted.", "success")
    return redirect(url_for("concerts.concert_list"))

"""Attended concerts: log, view, review, remove. Tables: attended, event (+ artist, venue).

Business rules (Milestone 1):
  2. A user can log an event only once  -> PRIMARY KEY (user_id, event_id)
  3. Ranks are 1..N per user, no gaps    -> new logs go to N+1; removals shift ranks up
  4. Only past events can be attended    -> INSERT ... SELECT ... WHERE event_date <= NOW()
Every query is scoped to current_user.id, so users only touch their own rows.
"""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import Length, Optional

from db import execute, query_all, query_one, transaction

bp = Blueprint("attendance", __name__)


def _strip(value):
    if isinstance(value, str):
        value = value.strip()
    return value or None  # empty -> NULL


class AttendanceForm(FlaskForm):
    notes = TextAreaField("Review / notes", filters=[_strip],
                          validators=[Optional(), Length(max=255)])
    attended_with = StringField("Who did you go with?", filters=[_strip],
                                validators=[Optional(), Length(max=255)])
    seat_section = StringField("Seat / section", filters=[_strip],
                               validators=[Optional(), Length(max=255)])


class LogForm(AttendanceForm):
    # Choices (#1..#N+1) are filled in by the route, since N depends on the user.
    rank = SelectField("Where does it rank?", coerce=int)


def _move_rank(cursor, user_id, event_id, new_rank):
    """Move one attended concert to new_rank, shifting the others so ranks stay
    1..N with no gaps or repeats (rule 3). Must run inside transaction().
    Returns the rank actually used (clamped to 1..N)."""
    # Lock ALL of this user's rows: nobody else can change their ranks until commit.
    cursor.execute(
        "SELECT event_id, rank_position FROM attended WHERE user_id = %s FOR UPDATE",
        (user_id,),
    )
    rows = cursor.fetchall()
    old_rank = next((r["rank_position"] for r in rows if r["event_id"] == event_id), None)
    if old_rank is None:
        return None
    new_rank = max(1, min(new_rank, len(rows)))

    if new_rank < old_rank:    # moving up: the ones in between slide down one
        cursor.execute(
            "UPDATE attended SET rank_position = rank_position + 1 "
            "WHERE user_id = %s AND rank_position >= %s AND rank_position < %s",
            (user_id, new_rank, old_rank),
        )
    elif new_rank > old_rank:  # moving down: the ones in between slide up one
        cursor.execute(
            "UPDATE attended SET rank_position = rank_position - 1 "
            "WHERE user_id = %s AND rank_position > %s AND rank_position <= %s",
            (user_id, old_rank, new_rank),
        )
    # Milestone 2: "Update a concert ranking" via the stored procedure
    # (database/schema/procedures.sql). It updates just this one row; encore_app has
    # EXECUTE on this procedure only. Runs inside the same transaction.
    cursor.execute(
        "CALL updateConcertRanking(%s, %s, %s)",
        (user_id, event_id, new_rank),
    )
    return new_rank


def _concert_summary(event_id):
    """Artist / venue / date for the form page header, or 404."""
    concert = query_one(
        """
        SELECT event.event_id, event.event_date, artist.name AS artist_name,
               venue.name AS venue_name, venue.city
        FROM event
        JOIN artist ON event.artist_id = artist.artist_id
        JOIN venue  ON event.venue_id  = venue.venue_id
        WHERE event.event_id = %s
        """,
        (event_id,),
    )
    if concert is None:
        abort(404)
    return concert


@bp.route("/my-concerts")
@login_required
def my_concerts():
    # Milestone 2: "View a user's attended concerts and rankings".
    concerts = query_all(
        """
        SELECT attended.event_id, attended.rank_position, attended.notes,
               attended.attended_with, attended.seat_section,
               artist.name AS artist_name, venue.name AS venue_name, venue.city,
               event.event_date
        FROM attended
        JOIN event  ON attended.event_id = event.event_id
        JOIN artist ON event.artist_id   = artist.artist_id
        JOIN venue  ON event.venue_id    = venue.venue_id
        WHERE attended.user_id = %s
        ORDER BY attended.rank_position
        """,
        (current_user.id,),
    )
    return render_template("my_concerts.html", concerts=concerts)


@bp.route("/my-concerts/<int:event_id>/log", methods=["GET", "POST"])
@login_required
def log(event_id):
    concert = _concert_summary(event_id)
    form = LogForm()
    count = query_one("SELECT COUNT(*) AS n FROM attended WHERE user_id = %s",
                      (current_user.id,))["n"]
    form.rank.choices = [(i, f"#{i}") for i in range(1, count + 2)]
    if request.method == "GET":
        form.rank.data = count + 1  # default: bottom of the list

    if form.validate_on_submit():
        try:
            with transaction() as cursor:
                # Lock this user's attended rows so two simultaneous logs can't both
                # read the same MAX and both take rank N+1.
                cursor.execute(
                    "SELECT COALESCE(MAX(rank_position), 0) + 1 AS next_rank "
                    "FROM attended WHERE user_id = %s FOR UPDATE",
                    (current_user.id,),
                )
                next_rank = cursor.fetchone()["next_rank"]

                # Milestone 2: "Record an attended concert". Inserts only if the
                # event exists and is in the past (rule 4).
                cursor.execute(
                    "INSERT INTO attended "
                    "(user_id, event_id, rank_position, notes, attended_with, seat_section) "
                    "SELECT %s, event_id, %s, %s, %s, %s "
                    "FROM event WHERE event_id = %s AND event_date <= NOW()",
                    (current_user.id, next_rank, form.notes.data,
                     form.attended_with.data, form.seat_section.data, event_id),
                )
                inserted = cursor.rowcount
                # Then move it from the bottom to the rank the user picked.
                if inserted and form.rank.data < next_rank:
                    next_rank = _move_rank(cursor, current_user.id, event_id, form.rank.data)
        except mysql.connector.IntegrityError as err:
            if err.errno != 1062:  # duplicate (user_id, event_id) primary key
                raise
            flash("You've already logged this concert.", "info")
            return redirect(url_for("attendance.my_concerts"))

        if inserted:
            flash(f"Logged! It's #{next_rank} in your rankings.", "success")
            return redirect(url_for("attendance.my_concerts"))
        flash("Only past concerts can be logged as attended.", "warning")
        return redirect(url_for("concerts.concert_detail", event_id=event_id))

    return render_template("attendance_form.html", form=form, concert=concert, mode="log")


@bp.route("/my-concerts/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit(event_id):
    concert = _concert_summary(event_id)
    row = query_one(
        "SELECT notes, attended_with, seat_section FROM attended "
        "WHERE user_id = %s AND event_id = %s",
        (current_user.id, event_id),
    )
    if row is None:
        abort(404)  # not logged by this user

    # On GET, pre-fill the form with the saved values; on POST, use what was submitted.
    form = AttendanceForm(data=row)
    if form.validate_on_submit():
        # Milestone 2: "Update a concert review".
        execute(
            "UPDATE attended SET notes = %s, attended_with = %s, seat_section = %s "
            "WHERE user_id = %s AND event_id = %s",
            (form.notes.data, form.attended_with.data, form.seat_section.data,
             current_user.id, event_id),
        )
        flash("Review saved.", "success")
        return redirect(url_for("attendance.my_concerts"))

    return render_template("attendance_form.html", form=form, concert=concert, mode="edit")


@bp.route("/my-concerts/<int:event_id>/rank", methods=["POST"])
@login_required
def rerank(event_id):
    try:
        new_rank = int(request.form.get("rank", ""))
    except ValueError:
        flash("Pick a rank from the list.", "warning")
        return redirect(url_for("attendance.my_concerts"))

    with transaction() as cursor:
        final_rank = _move_rank(cursor, current_user.id, event_id, new_rank)

    if final_rank is None:
        flash("That concert isn't in your list.", "warning")
    else:
        flash(f"Moved to #{final_rank}.", "success")
    return redirect(url_for("attendance.my_concerts"))


@bp.route("/my-concerts/<int:event_id>/remove", methods=["POST"])
@login_required
def remove(event_id):
    with transaction() as cursor:
        cursor.execute(
            "SELECT rank_position FROM attended "
            "WHERE user_id = %s AND event_id = %s FOR UPDATE",
            (current_user.id, event_id),
        )
        row = cursor.fetchone()
        if row is None:
            removed_rank = None
        else:
            removed_rank = row["rank_position"]
            # Milestone 2: "Remove an attended concert". Only the attended row is
            # deleted; the shared event/artist/venue are untouched (rule 6).
            cursor.execute(
                "DELETE FROM attended WHERE user_id = %s AND event_id = %s",
                (current_user.id, event_id),
            )
            # Close the gap so ranks stay 1..N (rule 3).
            if removed_rank is not None:
                cursor.execute(
                    "UPDATE attended SET rank_position = rank_position - 1 "
                    "WHERE user_id = %s AND rank_position > %s",
                    (current_user.id, removed_rank),
                )

    if row is None:
        flash("That concert isn't in your list.", "warning")
    else:
        flash("Removed from your concerts.", "info")
    return redirect(url_for("attendance.my_concerts"))

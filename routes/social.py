"""Profiles, follow/unfollow, followers/following, edit profile, people search.
Tables: user, follows, attended (+ event, artist, venue for the concert list).

Public pages never select email or password_hash. Mutations use current_user.id.
Business rule 5 (no self-following) is enforced in the INSERT itself.
"""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField
from wtforms.validators import DataRequired, Length, Optional

from constants import US_STATE_CHOICES
from db import execute, query_all, query_one

bp = Blueprint("social", __name__)

# Columns that are safe to show anyone. Never add email or password_hash here.
PUBLIC_USER_COLUMNS = "user.user_id, user.username, user.display_name, user.home_city, user.home_state"


def _strip(value):
    if isinstance(value, str):
        value = value.strip()
    return value or None


class ProfileForm(FlaskForm):
    display_name = StringField("Display name", filters=[_strip],
                               validators=[DataRequired(), Length(max=100)])
    home_city = StringField("Home city (optional)", filters=[_strip],
                            validators=[Optional(), Length(max=100)])
    home_state = SelectField("State (optional)", choices=US_STATE_CHOICES)


def _get_public_user(user_id):
    user = query_one(
        f"SELECT {PUBLIC_USER_COLUMNS}, user.created_at FROM user WHERE user.user_id = %s",
        (user_id,),
    )
    if user is None:
        abort(404)
    return user


@bp.route("/users")
def people():
    q = request.args.get("q", "").strip()[:50]
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        users = query_all(
            f"SELECT {PUBLIC_USER_COLUMNS} FROM user "
            "WHERE user.username LIKE %s OR user.display_name LIKE %s "
            "ORDER BY user.username LIMIT 50",
            (pattern, pattern),
        )
    else:
        users = query_all(
            f"SELECT {PUBLIC_USER_COLUMNS} FROM user ORDER BY user.created_at DESC, user.user_id DESC LIMIT 50"
        )
    return render_template("people.html", users=users, q=q)


@bp.route("/users/<int:user_id>")
def profile(user_id):
    # Milestone 2: "View a user profile".
    user = _get_public_user(user_id)

    # Derived counts (rule 11: computed, never stored).
    counts = query_one(
        "SELECT (SELECT COUNT(*) FROM follows WHERE follower_id = %s) AS following, "
        "       (SELECT COUNT(*) FROM follows WHERE followee_id = %s) AS followers, "
        "       (SELECT COUNT(*) FROM wishlist WHERE user_id = %s) AS wishlisted",
        (user_id, user_id, user_id),
    )
    concerts = query_all(
        """
        SELECT attended.event_id, attended.rank_position, attended.notes,
               artist.artist_id, artist.name AS artist_name, event.tour_name,
               venue.name AS venue_name, venue.city, venue.state, event.event_date
        FROM attended
        JOIN event  ON attended.event_id = event.event_id
        JOIN artist ON event.artist_id   = artist.artist_id
        JOIN venue  ON event.venue_id    = venue.venue_id
        WHERE attended.user_id = %s
        ORDER BY attended.rank_position
        """,
        (user_id,),
    )
    # Milestone 2 section 8: "Find users who attended the same concerts" (IN subquery),
    # excluding the profile's own user.
    shared_fans = query_all(
        f"""
        SELECT DISTINCT {PUBLIC_USER_COLUMNS}
        FROM user
        JOIN attended ON user.user_id = attended.user_id
        WHERE attended.event_id IN (
            SELECT event_id
            FROM attended
            WHERE user_id = %s
        )
        AND user.user_id <> %s
        ORDER BY user.username
        LIMIT 12
        """,
        (user_id, user_id),
    )
    is_me = current_user.is_authenticated and current_user.id == user_id
    i_follow = (current_user.is_authenticated and not is_me and query_one(
        "SELECT 1 AS yes FROM follows WHERE follower_id = %s AND followee_id = %s",
        (current_user.id, user_id),
    ) is not None)

    return render_template("profile.html", user=user, counts=counts, concerts=concerts,
                           shared_fans=shared_fans, is_me=is_me, i_follow=i_follow)


@bp.route("/users/<int:user_id>/following")
def following(user_id):
    user = _get_public_user(user_id)
    # Milestone 2: "View users someone follows".
    users = query_all(
        f"SELECT {PUBLIC_USER_COLUMNS} FROM follows "
        "JOIN user ON follows.followee_id = user.user_id "
        "WHERE follows.follower_id = %s ORDER BY follows.created_at DESC",
        (user_id,),
    )
    return render_template("follow_list.html", user=user, users=users, kind="following")


@bp.route("/users/<int:user_id>/followers")
def followers(user_id):
    user = _get_public_user(user_id)
    # Milestone 2: "View a user's followers".
    users = query_all(
        f"SELECT {PUBLIC_USER_COLUMNS} FROM follows "
        "JOIN user ON follows.follower_id = user.user_id "
        "WHERE follows.followee_id = %s ORDER BY follows.created_at DESC",
        (user_id,),
    )
    return render_template("follow_list.html", user=user, users=users, kind="followers")


@bp.route("/users/<int:user_id>/follow", methods=["POST"])
@login_required
def follow(user_id):
    # Milestone 2: "Follow another user". The SELECT only produces a row if the
    # target exists AND is not yourself (rule 5).
    try:
        added = execute(
            "INSERT INTO follows (follower_id, followee_id) "
            "SELECT %s, user_id FROM user WHERE user_id = %s AND user_id <> %s",
            (current_user.id, user_id, current_user.id),
        )
    except mysql.connector.IntegrityError as err:
        if err.errno != 1062:  # already following: (follower_id, followee_id) PK
            raise
        added = None
        flash("You already follow this user.", "info")

    if added:
        flash("Following!", "success")
    elif added == 0:
        if user_id == current_user.id:
            flash("You can't follow yourself.", "warning")
        else:
            abort(404)
    return redirect(url_for("social.profile", user_id=user_id))


@bp.route("/users/<int:user_id>/unfollow", methods=["POST"])
@login_required
def unfollow(user_id):
    # Milestone 2: "Unfollow another user". Scoped to the logged-in follower.
    removed = execute(
        "DELETE FROM follows WHERE follower_id = %s AND followee_id = %s",
        (current_user.id, user_id),
    )
    flash("Unfollowed." if removed else "You weren't following this user.",
          "info" if removed else "warning")
    return redirect(url_for("social.profile", user_id=user_id))


@bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    current = query_one(
        "SELECT display_name, home_city, home_state FROM user WHERE user_id = %s",
        (current_user.id,),
    )
    # Pre-fill on GET. A saved state that isn't in the list shows as "—".
    form = ProfileForm(data={**current, "home_state": current["home_state"] or ""})
    if form.validate_on_submit():
        # Milestone 2: "Update profile information".
        execute(
            "UPDATE user SET display_name = %s, home_city = %s, home_state = %s "
            "WHERE user_id = %s",
            (form.display_name.data, form.home_city.data, form.home_state.data or None,
             current_user.id),
        )
        flash("Profile updated.", "success")
        return redirect(url_for("social.profile", user_id=current_user.id))
    return render_template("edit_profile.html", form=form)

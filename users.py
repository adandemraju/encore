"""Logged-in user support for Flask-Login.

Flask-Login stores only the user_id in the signed session cookie. On every
request, load_user() rebuilds `current_user` from the database.
password_hash is deliberately never loaded here.
"""
from flask_login import LoginManager, UserMixin

from db import query_one

login_manager = LoginManager()
login_manager.login_view = "auth.login"            # where @login_required redirects
login_manager.login_message = "Please log in to see that page."
login_manager.login_message_category = "warning"   # Bootstrap alert color


class User(UserMixin):
    """The logged-in user. UserMixin supplies is_authenticated, get_id(), etc."""

    def __init__(self, row):
        self.id = row["user_id"]
        self.username = row["username"]
        self.display_name = row["display_name"] or row["username"]


def get_user_by_id(user_id):
    row = query_one(
        "SELECT user_id, username, display_name FROM user WHERE user_id = %s",
        (user_id,),
    )
    return User(row) if row else None


@login_manager.user_loader
def load_user(user_id):
    # user_id comes from the session cookie as a string.
    try:
        return get_user_by_id(int(user_id))
    except (TypeError, ValueError):
        return None

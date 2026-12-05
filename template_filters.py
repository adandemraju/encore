"""Small Jinja helpers for the social-style UI (registered in app.py)."""
from datetime import datetime, timezone


def _db_now():
    """Cloud SQL stores CURRENT_TIMESTAMP in UTC, so compare against UTC (naive)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def shortdate(value, month="%b", year=True):
    """date -> 'Mar 4, 2025' (no leading zero on the day).

    Builds the day from value.day because strftime's "%-d" only works on
    Mac/Linux and raises ValueError on Windows. Pass month="%B" for 'March'.
    """
    if not value:
        return ""
    text = f"{value.strftime(month)} {value.day}"
    return f"{text}, {value.year}" if year else text


def timeago(value):
    """datetime -> '5m', '3h', '2d', or 'Mar 4, 2025' for older dates."""
    if not value:
        return ""
    seconds = (_db_now() - value).total_seconds()
    if seconds < 0:                      # future dates (e.g. upcoming events)
        return shortdate(value)
    for limit, size, unit in ((60, 1, "s"), (3600, 60, "m"), (86400, 3600, "h"), (604800, 86400, "d")):
        if seconds < limit:
            return f"{int(seconds // size)}{unit}"
    if seconds < 31536000:
        return shortdate(value, year=False)
    return shortdate(value)


def initials(name):
    """'Concert Fan 31' -> 'CF'; 'ana' -> 'A'."""
    parts = [p for p in str(name or "?").split() if p[0].isalpha()]
    return ("".join(p[0] for p in parts[:2]) or str(name or "?")[0]).upper()


def avatar_hue(user_id):
    """Stable color per user (0-359) so each avatar looks distinct."""
    return (int(user_id or 0) * 137) % 360


def register(app):
    app.jinja_env.filters["timeago"] = timeago
    app.jinja_env.filters["shortdate"] = shortdate
    app.jinja_env.filters["initials"] = initials
    app.jinja_env.filters["avatar_hue"] = avatar_hue

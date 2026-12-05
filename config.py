import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _env_flag(name, default="false"):
    """Read a true/false setting from the environment."""
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes")


class Config:
    # Signs session cookies and CSRF tokens. Must be set in .env (never commit it).
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Cookie hardening: JavaScript cannot read the session cookie,
    # and it is not sent on cross-site POSTs.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    # Same cross-site protection for the "keep me logged in" cookie
    # (Flask-Login leaves SameSite unset by default).
    REMEMBER_COOKIE_SAMESITE = "Lax"
    # "Keep me logged in" lasts 14 days (Flask-Login's default is 365).
    REMEMBER_COOKIE_DURATION = timedelta(days=14)

    # Only send cookies over HTTPS. Keep false locally (http://127.0.0.1),
    # set SESSION_COOKIE_SECURE=true in production (Cloud Run uses HTTPS).
    SESSION_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    # Reject any request body over 1 MB with 413. The largest form (a setlist,
    # capped at 20,000 characters) is far smaller, and the app takes no uploads.
    MAX_CONTENT_LENGTH = 1024 * 1024

    @classmethod
    def validate(cls):
        """Fail fast with a clear message instead of running with an insecure key."""
        if not cls.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY is not set. Add SECRET_KEY=<random value> to your .env file."
            )

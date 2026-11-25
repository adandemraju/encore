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
    # "Keep me logged in" lasts 14 days (Flask-Login's default is 365).
    REMEMBER_COOKIE_DURATION = timedelta(days=14)

    # Only send cookies over HTTPS. Keep false locally (http://127.0.0.1),
    # set SESSION_COOKIE_SECURE=true in production (Cloud Run uses HTTPS).
    SESSION_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    @classmethod
    def validate(cls):
        """Fail fast with a clear message instead of running with an insecure key."""
        if not cls.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY is not set. Add SECRET_KEY=<random value> to your .env file."
            )

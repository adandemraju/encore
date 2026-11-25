from flask import Blueprint, render_template
from flask_wtf.csrf import CSRFError

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template("index.html")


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

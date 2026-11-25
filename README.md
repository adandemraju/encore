# Encore

CS 4750 Concert Tracking Database Project

## Prerequisites

- VS Code
- Git
- Python 3
- Access to the Encore GitHub repository
- Access to the Encore GCP project

## 1. Clone the Repository

Accept the GitHub invitation and clone the Encore repository into VS Code.

## 2. Install VS Code Extensions

- SQLTools
- SQLTools MySQL/MariaDB/TiDB Driver

## 3. Install Google Cloud Tools (Mac)

Using Homebrew, run:

```bash
brew install cloud-sql-proxy
brew install --cask gcloud-cli
```

## 4. Authenticate with Google Cloud

```bash
gcloud auth application-default login
```

Sign in using the Google account associated with the Encore GCP project.

## 5. Start the Cloud SQL Auth Proxy

```bash
cloud-sql-proxy encore-512220:us-east4:encore-4750
```

Keep this terminal running while working with the database or the app.

## 6. Configure SQLTools

| Field | Value |
|---|---|
| Connection name | Encore |
| Driver | MySQL |
| Server | 127.0.0.1 |
| Port | 3306 |
| Database | encore |
| Username | root |
| Password mode | SQLTools Driver Credentials |
| Password | Obtain privately from the team |
| SSL | Disabled (proxy handles encryption) |

Test the connection, save it, and connect.

## 7. Test the Database

Open database/queries.sql and click Run on active connection.

```sql
SELECT * FROM artist;
```

## 8. Set Up the Flask App

In a new terminal (keep the proxy running), from the repo root:

```bash
python3 -m venv .venv          # only the first time
source .venv/bin/activate
pip install -r requirements.txt
```

Create a file named `.env` in the repo root (it is git-ignored, never commit it):

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=encore
DB_USER=encore_app
DB_PASSWORD=<get privately from the team>
```

Make sure the last line ends with a newline (press Enter after it), then add your own
random secret key. This appends it without printing it:

```bash
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" >> .env
```

Run it **once**. Each teammate generates their own key; it is never shared.

### Check your setup

```bash
python -c "from config import Config; Config.validate(); print('SECRET_KEY set:', bool(Config.SECRET_KEY))"
python -c "import db; db.get_db_connection().close(); print('DB OK')"
```

| Error | Fix |
|---|---|
| `RuntimeError: SECRET_KEY is not set` | Add the SECRET_KEY line to `.env` |
| `ModuleNotFoundError` | Run `source .venv/bin/activate` |
| `Can't connect to MySQL server on '127.0.0.1'` | Start the Cloud SQL proxy |
| `Access denied for user 'encore_app'` | Check `.env`; each setting must be on its own line |

## 9. Run the App

```bash
python app.py
```

Open **http://127.0.0.1:5001** (port **5001**, not 5000).

> macOS AirPlay Receiver uses port 5000 and answers with "HTTP ERROR 403 Access denied".
> If you see that page, check the port in the address bar.

After changing the port or `.env`, stop the server with Ctrl+C and start it again.

## Project Structure

```text
app.py            create_app(): loads config, enables CSRF, registers blueprints
config.py         SECRET_KEY and cookie security settings
db.py             database connection + query helpers
routes/           one file (blueprint) per feature area
templates/        Jinja templates; every page extends base.html
static/css/       custom CSS (Bootstrap is loaded in base.html)
database/         SQL files (constraints.sql was applied manually as root)
```

## Team Workflow

### Who owns what

| File | Feature | Owner |
|---|---|---|
| `routes/main.py`, `routes/auth.py` | Home, error pages, register/login | Developer 1 |
| `routes/concerts.py` | Discover, search/filter/sort, artists, venues, setlists, popularity | Developer 2 |
| `routes/attendance.py`, `routes/wishlist.py`, `routes/social.py` | My concerts, ranking, wishlist, profiles, following | Developer 3 |

Edit only your own route files and templates when possible. Changes to shared files
(`app.py`, `db.py`, `config.py`, `templates/base.html`) should be discussed first.

### Branches

```bash
git checkout main && git pull
git checkout -b feature/<area>       # e.g. feature/wishlist
# ...work, commit small steps...
git push -u origin feature/<area>    # then open a pull request
```

### Writing database code

Use the helpers in `db.py`. **Always** pass user input as parameters (`%s`), never
with f-strings or string concatenation:

```python
from db import query_all, query_one, execute, transaction

concerts = query_all(
    "SELECT event_id, event_date FROM event WHERE venue_id = %s ORDER BY event_date",
    (venue_id,),
)
user = query_one("SELECT user_id, username FROM user WHERE user_id = %s", (user_id,))

# Returns rows affected; 0 means not found / not owned by this user.
removed = execute(
    "DELETE FROM wishlist WHERE user_id = %s AND event_id = %s",
    (current_user_id, event_id),
)

# Several writes that must all succeed or all roll back:
with transaction() as cursor:
    cursor.execute("UPDATE ...", (...))
    cursor.execute("UPDATE ...", (...))
```

- Select only the columns you need. Never send `password_hash` to a page.
- Do not use `SELECT *` on the `user` table.

### Writing pages

```html
{% extends "base.html" %}
{% block title %}Wishlist{% endblock %}
{% block content %}
  <form method="post" action="{{ url_for('wishlist.wishlist') }}">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    ...
  </form>
{% endblock %}
```

- Every POST form needs the `csrf_token` hidden input, or it is rejected with a 400 error.
- Link with `url_for("blueprint.function")`, not hard-coded URLs.
- Show messages with `flash("Added to wishlist", "success")` (also `danger`, `warning`, `info`).
- Use POST (not GET) for anything that adds, changes or deletes data.

## Important Notes

- Restart the Cloud SQL Auth Proxy whenever you begin a new session and it is not already running.
- Never commit passwords, `.env` or Google Cloud credentials.
- Everyone is connected to the same live database. Your test data is visible to teammates.
- Be careful when running UPDATE, DELETE, DROP, or ALTER statements.
- Pull the latest changes before starting work.
- Use feature branches and pull requests when developing new features.

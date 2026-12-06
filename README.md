# Encore

A concert tracking and discovery web app for **CS 4750: Database Systems** (UVA).
Log the shows you've been to, rank them, keep a wishlist of upcoming concerts, follow
other fans and see what they're going to.

**Stack:** Python · Flask · Jinja · Bootstrap 5 · MySQL 8 on Google Cloud SQL ·
mysql-connector-python (explicit, parameterized SQL, no ORM) · Flask-Login · Flask-WTF

## Features

| Area | What you can do | Main SQL |
|---|---|---|
| Accounts | Register, log in (username or email), stay signed in, edit profile | `INSERT`/`SELECT`/`UPDATE user`, password hashing |
| Discover | Browse concerts; search by artist; filter by city, genre and max price; sort by date or price | `JOIN`s, `LIKE`, allowlisted `ORDER BY` |
| Concert page | Artist (band or solo), genres, venue, setlist with encore, fan counts | `LEFT JOIN band / solo_artist`, `COUNT` |
| Add a concert | Add a missing show, creating a new artist, venue and setlist if needed | One transaction across 6 tables |
| Edit / delete | The person who added a concert can fix it, or delete it while no one else depends on it | Ownership checks, row locks, FK `NO ACTION` |
| My Concerts | Log past shows, pick and reorder their rank, write reviews, remove | Transactions, `SELECT … FOR UPDATE`, `CALL updateConcertRanking` |
| Wishlist | Save upcoming shows | `INSERT … SELECT … WHERE event_date > NOW()` |
| Social | Follow fans, view followers/following, home feed, "fans who were also there" | `UNION ALL` feed, `IN` subquery |
| Trending | Most attended / wishlisted, concerts with more than 10 fans, above-average attendance | `GROUP BY`, `HAVING`, nested `AVG` subquery |

## Database

11 normalized tables from Milestone 2: `user`, `artist`, `band`, `solo_artist`,
`artist_genre`, `venue`, `event`, `setlist_song`, `attended`, `wishlist`, `follows`.

All SQL is in three files ([`database/README.md`](database/README.md) explains them):
1. [`01_create_tables.sql`](database/01_create_tables.sql): how we created the tables
2. [`02_load_data.sql`](database/02_load_data.sql): how we loaded the data
3. [`03_advanced_sql.sql`](database/03_advanced_sql.sql): constraints, stored procedure and the app's advanced queries

The app connects as `encore_app`, which can only `SELECT, INSERT, UPDATE, DELETE` on
`encore.*` and `EXECUTE` the ranking procedure. `root` is for administration only.

## Setup

Two ways to run Encore:

- **Option A: the team's live database** on Google Cloud SQL. Needs a Google account with
  access to the Encore GCP project.
- **Option B: your own MySQL 8.** For anyone without access to our GCP project (e.g.
  graders). Rebuilds the same database locally from the SQL files.

Commands are shown for **macOS** (Terminal) and **Windows** (PowerShell, e.g. the VS Code
terminal). Run them from the repo root.

### 1. Tools
Install Git, Python 3 and VS Code (optionally with the **SQLTools** and **SQLTools
MySQL/MariaDB/TiDB Driver** extensions for browsing data).

For Option A, also install the Google Cloud tools and sign in:

| macOS | Windows |
|---|---|
| `brew install --cask gcloud-cli`<br>`brew install cloud-sql-proxy` | Install the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), then:<br>`gcloud components install cloud-sql-proxy` |

```bash
gcloud auth application-default login   # sign in with the account that has access to the Encore GCP project
```

For Option B, install **MySQL 8** instead (no Google Cloud tools needed). See step 5.

### 2. Python environment

| | macOS | Windows |
|---|---|---|
| Create (first time only) | `python3 -m venv .venv` | `python -m venv .venv` |
| Activate (every new terminal) | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |
| Install packages | `pip install -r requirements.txt` | `pip install -r requirements.txt` |

On Windows, if activation fails with "running scripts is disabled on this system", run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

### 3. Create `.env`
Copy the template. `.env` is git-ignored; never commit it.

| macOS | Windows |
|---|---|
| `cp .env.example .env` | `Copy-Item .env.example .env` |

Open `.env` in VS Code and fill in:

- `DB_PASSWORD`: Option A: get it privately from the team. Option B: the password you set in step 5.
- `SECRET_KEY`: generate your own (each person uses a different one) and paste it in:

  ```bash
  python -c "import secrets; print(secrets.token_hex(32))"
  ```

Edit `.env` in VS Code rather than writing it from PowerShell: Windows PowerShell can add
an invisible byte-order mark that breaks the first line.

### 4. Option A: start the Cloud SQL Auth Proxy
Keep this running in its own terminal whenever you use the database or the app:

```bash
cloud-sql-proxy encore-512220:us-east4:encore-4750
```

### 5. Option B: build the database in your own MySQL 8
Skip this for Option A: the live database already has all of it, and these files must
**not** be run against it.

1. Install MySQL 8 (macOS: `brew install mysql` then `brew services start mysql`;
   Windows: the [MySQL Installer](https://dev.mysql.com/downloads/installer/)). It should
   listen on `127.0.0.1:3306`.
2. Run the first two files as root, in order (works on macOS and Windows):

   ```bash
   mysql -u root -p -e "source database/01_create_tables.sql"
   mysql -u root -p -e "source database/02_load_data.sql"
   ```

3. Run **only sections 1 and 2** of `database/03_advanced_sql.sql` as root: everything
   from the top down to the line `-- 3. Multi-table joins, search, filter and sort`
   (the CHECK constraints, the `updateConcertRanking` procedure and its `GRANT`). Open
   the file in SQLTools or MySQL Workbench, select those lines and run them.
   Sections 3–9 are example queries for the report; some of them insert, delete or
   renumber rows.
4. `01` creates the app's account with a placeholder password. Set a real one as root,
   and put the same value in `.env` as `DB_PASSWORD`:

   ```sql
   ALTER USER 'encore_app'@'%' IDENTIFIED BY '<choose a password>';
   ```

Keep `DB_HOST=127.0.0.1`, `DB_PORT=3306`, `DB_NAME=encore` and `DB_USER=encore_app` in `.env`.

### 6. Check

```bash
python -c "from config import Config; Config.validate(); print('SECRET_KEY set')"
python -c "import db; db.get_db_connection().close(); print('DB OK')"
```

| Error | Fix |
|---|---|
| `RuntimeError: SECRET_KEY is not set` | Add the `SECRET_KEY` value to `.env` |
| `ModuleNotFoundError` | Activate the virtual environment (step 2) |
| `Can't connect to MySQL server on '127.0.0.1'` | Option A: start the Cloud SQL proxy. Option B: start MySQL |
| `Access denied for user 'encore_app'` | Check `DB_PASSWORD` in `.env`; each setting must be on its own line |

### 7. Run

```bash
python app.py
```

Open **http://127.0.0.1:5001**. Use port 5001: on macOS, AirPlay Receiver uses port 5000
and answers with "HTTP ERROR 403 Access denied". After changing `.env`, stop the server
with Ctrl+C and start it again.

To log in, register a new account: the seeded `concertfanNN` users have no password, so
they can't log in.

### 8. SQLTools (optional, for browsing data)

| Field | Value |
|---|---|
| Server / Port | 127.0.0.1 / 3306 (through the proxy, or your own MySQL) |
| Database | encore |
| Username | `encore_app` (only administrators use `root`, for schema changes) |
| Password | Option A: obtain privately from the team. Option B: the one you set in step 5 |
| SSL | Disabled (the proxy encrypts the connection) |

## Deployment (Google Cloud Run)

**Live app:** https://encore-477799269290.us-east4.run.app

The app runs on Cloud Run in `us-east4`, the same region as the Cloud SQL database. The
container (see `Dockerfile`) runs the app with Gunicorn; debug mode is never on.

| Piece | Setting |
|---|---|
| Database connection | `--add-cloudsql-instances` mounts the Cloud SQL socket at `/cloudsql/encore-512220:us-east4:encore-4750`; `db.py` uses it when `INSTANCE_UNIX_SOCKET` is set (no proxy needed) |
| Secrets | `DB_PASSWORD` and `SECRET_KEY` come from Secret Manager (`encore-db-password`, `encore-secret-key`), never from the image. `.gcloudignore` keeps `.env` out of the upload |
| Identity | Service account `encore-run` with only **Cloud SQL Client** and **Secret Manager Secret Accessor** on the two secrets |
| HTTPS | Provided by Cloud Run; `SESSION_COOKIE_SECURE=true` so cookies are only sent over HTTPS |

One-time setup (already done, for reference):

```bash
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com sqladmin.googleapis.com
gcloud secrets create encore-db-password --data-file=-   # paste the value, then Ctrl+D
gcloud secrets create encore-secret-key  --data-file=-
gcloud iam service-accounts create encore-run
gcloud projects add-iam-policy-binding encore-512220 \
  --member=serviceAccount:encore-run@encore-512220.iam.gserviceaccount.com --role=roles/cloudsql.client
gcloud secrets add-iam-policy-binding encore-db-password \
  --member=serviceAccount:encore-run@encore-512220.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor
gcloud secrets add-iam-policy-binding encore-secret-key \
  --member=serviceAccount:encore-run@encore-512220.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor
```

Deploy (and redeploy after every change), from the repo root:

```bash
gcloud run deploy encore --source . --project encore-512220 --region us-east4 \
  --service-account encore-run@encore-512220.iam.gserviceaccount.com \
  --add-cloudsql-instances encore-512220:us-east4:encore-4750 \
  --set-env-vars INSTANCE_UNIX_SOCKET=/cloudsql/encore-512220:us-east4:encore-4750,DB_NAME=encore,DB_USER=encore_app,SESSION_COOKIE_SECURE=true \
  --set-secrets DB_PASSWORD=encore-db-password:latest,SECRET_KEY=encore-secret-key:latest \
  --allow-unauthenticated --max-instances 3 --memory 512Mi
```

Logs: `gcloud run services logs read encore --region us-east4`.

## Project structure

```text
app.py               create_app(): config, CSRF, login manager, blueprints (port 5001)
Dockerfile           Cloud Run container (Gunicorn); .gcloudignore keeps secrets out of uploads
config.py            SECRET_KEY and cookie security settings
.env.example         template for .env (copy to .env and fill in)
db.py                connection + query helpers (query_all, query_one, execute, transaction)
users.py             Flask-Login user loader
constants.py         US state list (dropdowns)
template_filters.py  |timeago, |initials, |avatar_hue for templates
routes/              one blueprint per feature
  main.py              home feed, error pages
  auth.py              register, login, logout
  concerts.py          browse/search/filter/sort, concert page, trending
  add_concert.py       add, edit and delete user-added concerts
  attendance.py        My Concerts: log, rank, review, remove
  wishlist.py          wishlist
  social.py            profiles, follow/unfollow, people search
templates/           Jinja pages (all extend base.html); _*.html are shared macros/partials
static/css/          theme (Bootstrap 5.3 dark mode + overrides)
database/            01_create_tables.sql, 02_load_data.sql, 03_advanced_sql.sql, setlist.fm importer
```

## Security

- **Passwords** are hashed with Werkzeug (scrypt). Login errors don't reveal whether a username exists.
- **SQL injection:** every query uses `%s` parameters. Sort columns come from a fixed allowlist, and LIKE wildcards are escaped.
- **CSRF:** Flask-WTF protects every POST. Changes are POST-only, and logout is a POST form.
- **Authorization:** private pages require login and use `current_user.id`, never an ID from the form. Updates and deletes include the owner in their `WHERE` clause.
- **Data exposure:** `email` and `password_hash` are never selected for public pages. Jinja escapes all output. Error pages hide stack traces.
- **Database:** the least-privilege `encore_app` account; CHECK, UNIQUE and foreign-key constraints; multi-step changes run in transactions.

## Team workflow

| File | Area |
|---|---|
| `routes/main.py`, `routes/auth.py` | Home feed, error pages, register/login |
| `routes/concerts.py`, `routes/add_concert.py` | Discover, concert pages, trending, user-added concerts |
| `routes/attendance.py`, `routes/wishlist.py`, `routes/social.py` | My Concerts, ranking, wishlist, profiles, following |

Discuss changes to shared files (`app.py`, `db.py`, `config.py`, `templates/base.html`,
`static/css/style.css`) first.

```bash
git checkout main && git pull
git checkout -b feature/<area>       # e.g. feature/wishlist
# work, commit small steps
git push -u origin feature/<area>    # then open a pull request
```

### Writing database code
Use the helpers in `db.py`, and **always** pass user input as `%s` parameters, never
with f-strings or string concatenation:

```python
from db import query_all, query_one, execute, transaction

concerts = query_all("SELECT event_id, event_date FROM event WHERE venue_id = %s", (venue_id,))
user = query_one("SELECT user_id, username FROM user WHERE user_id = %s", (user_id,))

# Returns rows affected; 0 means not found or not owned by this user.
removed = execute("DELETE FROM wishlist WHERE user_id = %s AND event_id = %s",
                  (current_user.id, event_id))

# Several writes that must all succeed or all roll back:
with transaction() as cursor:
    cursor.execute("UPDATE ...", (...))
    cursor.execute("UPDATE ...", (...))
```

Select only the columns you need; never send `password_hash` to a page.

### Writing pages
Extend `base.html`. Every POST form needs
`<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`, or it is rejected
with a 400 error. Link with `url_for("blueprint.function")`. Show messages with
`flash(msg, "success" | "danger" | "warning" | "info")`.

### Notes
- Everyone shares **one live database**: test data you create is visible to the whole team.
- Make schema changes only as reviewed SQL run as root, and add them to `database/01_create_tables.sql`.
- Never commit `.env`, passwords or Google Cloud credentials.

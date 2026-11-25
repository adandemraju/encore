# Encore — Project Context and Development Instructions

## 1. Project overview

Encore is a concert tracking and discovery web application for UVA CS 4750: Database Systems. This is a three-person team project. Final deadline: December 7, 2026, 10 AM.

Users should be able to register, log in, discover concerts, search/filter/sort events, view artists, venues and setlists, log attended concerts, edit reviews, rank concerts, maintain wishlists, follow other users, and view profiles and concert popularity.

The priority is demonstrating database programming, normalization, explicit SQL, security, and a working multi-user application. Keep the implementation simple and understandable enough for every teammate to explain during the demo.

## 2. Authoritative requirements

Read the original documents before implementing features. Recommended locations (not yet confirmed in the repository):

- `docs/milestone_1.pdf` (original: DB_Milestone_1.pdf)
- `docs/milestone_2.pdf` (original: DB Milestone 2.pdf, inside 440851724.zip)
- `docs/tables.sql` (original SQL export inside the same ZIP)
- `docs/final_requirements.txt` (original final deliverable instructions)

The final rubric and original milestone submissions take precedence over suggested architecture in this file. The live database is the source of truth for its current implementation, but discrepancies with the milestones must be flagged, not silently accepted or fixed. Ask for missing documents if necessary. Review SQL exports for credentials or personal information before committing them.

## 3. Selected technology stack

- Python, Flask, Jinja templates, HTML/CSS/JavaScript.
- Bootstrap recommended for responsive styling.
- MySQL 8 on Google Cloud SQL.
- mysql-connector-python for explicit SQL (no ORM required).
- Flask-Login, Flask-WTF, Werkzeug password hashing, python-dotenv.
- Gunicorn for production; Google Cloud Run planned for application hosting.
- Private GitHub repository `encore`, VS Code, SQLTools MySQL driver.
- Cloud SQL Auth Proxy for local connectivity.

Flask was selected over Django because the database already exists, has composite keys and a custom user table, and the assignment emphasizes explicit SQL. Do not introduce React, Django, an ORM, or other major frameworks without approval.

## 4. Completed work and current status

- [x] Private GitHub repository created and cloned locally.
- [x] Teammates invited to GitHub; both teammates shown as GCP project Owners.
- [x] MySQL instance and populated database from previous milestones.
- [x] Google Cloud CLI and Cloud SQL Auth Proxy installed locally.
- [x] Application Default Credentials configured locally.
- [x] SQLTools connected successfully as root for administration.
- [x] Python virtual environment created and activated.
- [x] Dependencies installed and requirements.txt generated.
- [x] .gitignore and .env created. (.env.example does NOT exist; user chose not to recreate it on 2026-11-24. README documents the required .env keys instead.)
- [x] Restricted MySQL account encore_app configured and grants verified.
- [x] On-demand GCP backup created (reported by user; verify successful status).
- [x] Basic Flask homepage works.
- [x] Reusable db.py connection works as encore_app.
- [x] Flask /artists route returns live database records.
- [x] Latest work pushed to origin/main (verified 2026-11-24). No secrets tracked in Git history.
- [x] Read-only live schema review completed 2026-11-24 (see section 8).
- [x] UNIQUE constraints applied by user as root 2026-11-24 (database/constraints.sql); verified via information_schema.
- [x] SECRET_KEY added to local .env; config.py loads and validates it.
- [x] db.py helpers (query_all, query_one, execute, transaction) with guaranteed cleanup and rollback.
- [x] App factory (create_app) with global CSRFProtect; six feature blueprints in routes/.
- [x] Bootstrap 5.3.3 base template (SRI hashes), nav, flash messages, home page, friendly 400/403/404/500 pages.
- [ ] Verify README and teammates' local setup (each needs own .env with SECRET_KEY).
- [ ] Commit CLAUDE.md (still untracked as of 2026-11-24).
- [ ] Independent SQL export to private storage (deferred by user).
- [x] Phase 3 authentication (2026-11-24): users.py (LoginManager, User, loader), register (scrypt hash, server-side validation, US state dropdown from constants.py, duplicate check + IntegrityError 1062), login by username or email (uniform error, dummy-hash timing, safe ?next, remember-me 14 days), POST logout, @login_required on /my-concerts and /wishlist. Test account `ananya_test` (user_id 27) registered by user via browser. user_id 26 was consumed by a rejected test INSERT (harmless AUTO_INCREMENT gap).
- [x] Phase 4a-4c (2026-11-24): /concerts browse+search/filter/sort, /concerts/<id> detail (band/solo, genres, venue, setlist), wishlist add/view/remove. database/upcoming_events.sql run by user as root: 5 SYNTHETIC 2027 events (event_id 9-13; Coldplay x3, Rick Astley x2) so rule 4 can be demoed. is_encore is 0 on all 91 existing setlist rows.
- [x] DONE 2026-11-24: database/import_setlistfm.py applied (312 statements, one transaction): +15 artists, +62 US venues, +80 real events (event_id 94-173, 16 tours x 5 US shows, 2021-06 to 2025-11), +2,237 setlist songs (76 encores). database/ticket_prices.sql applied: approximate per-tour average prices with sources; Foo Fighters left NULL. AUTO_INCREMENT gap 14-93 from a rolled-back test run (harmless). Imported events have 0 attendance/wishlist rows. Originally planned after Phase 4: setlist.fm/MusicBrainz import script for ~10-15 popular tours since 2020 (user approved option A: after Phase 4). Needs setlist.fm API key in .env; generate SQL for review, never auto-run.
- [x] Phase 4 complete (2026-11-24): attendance with chosen rank + reorder, social/profiles, /users People search. Second test account ananya_test2 exists.
- [x] Phase 5 complete (2026-11-24): all 31 Milestone 2 items integrated in the app (trending page, fans-also-there, CHECK constraints, updateConcertRanking via CALL).
- [x] database/simulate_activity.py applied 2026-11-24 (seed 4750): SYNTHETIC +124 attended (users 1-25, imported past shows, region-weighted, ranks appended) and +31 wishlist (2027 events only). Totals: attended 226, wishlist 107; rank check clean.
- [x] database/rebalance_popularity.py applied 2026-11-24 (seed 4751, user-approved): deleted 75 Milestone 2 seed wishlist rows on past events (rule 4 fix) and 75 seed attended rows on 2024 Coldplay shows, renumbered seed ranks (ROW_NUMBER), added 40 SYNTHETIC users concertfan26-65 (NULL password) with 238 attended (Taylor/Olivia/Harry-weighted) + 29 wishlist (2027 only). Totals: users 67, attended 389, wishlist 61. Milestone 2's 394-row counts no longer match; report must describe current data. New users are user_id 109-148 (29-108 consumed by rolled-back test runs; harmless gap).
- [x] database/us_only.sql applied 2026-11-24 (user chose fully US-only, resolves rule 9 discrepancy): synthetic 2027 events 9-13 moved to US venues (SoFi, MetLife, Soldier Field, MSG, Crypto.com); Milestone 2 events 1-8 (non-US 2024 Coldplay) deleted with 91 setlist songs + 27 attended; ranks renumbered; foreign venues 1-5 deleted. Now 85 events / 62 venues, all US. ananya_test lost its 2 logs. Section 8 notes about non-US venues and Sydney are now historical.
- [x] database/activity_touchup.py applied 2026-11-24 (seed 4752): SYNTHETIC users' attended/wishlist timestamps spread from join date to now (UTC); +354 follows weighted by shared concerts (total 430), ananya_test follows 11.
- [x] User-submitted concerts (2026-11-24, routes/add_concert.py, /concerts/new, @login_required): existing or NEW artist (band XOR solo, genres, mbid NULL) and venue (US state, 5-digit ZIP, 10-digit phone), date, tour, price, optional setlist ("Encore" line marks encores); ONE transaction; duplicate (artist, venue, day) redirects to existing event; past -> attendance.log, upcoming -> detail. No created_by column, so no edit/delete (rule 6). Tested with rolled-back transactions.
- [x] SCHEMA CHANGE 2026-11-24 (user ran database/event_created_by.sql as root): event.created_by INT NULL, FK fk_event_created_by -> user ON DELETE SET NULL. NULL = catalogue concert (read-only in app). #178 assigned to ananya_test. Must appear in final ER diagram/schema + report.
- [x] Edit/delete user-added concerts (routes/add_concert.py edit/delete, templates/edit_concert.html): creator only (403 otherwise); tour/price/setlist always editable; artist/venue/date locked once another user logged/wishlisted it; creator's own rows can't flip past/upcoming (rule 4); dup check (rule 1); delete only with no other fans, removes creator's attended (ranks closed) + wishlist + setlist in one transaction with event row FOR UPDATE; NO ACTION FK safety net (errno 1217/1451) verified.
- [ ] Social UI (approved 2026-11-24, Spotify-inspired dark theme): A theme+avatars DONE, B home feed (UNION ALL, Following/Everyone tabs, routes/main.py) DONE, C profile redesign DONE, D fan reviews on concert pages, E who-to-follow.
- [ ] Next: Phase 6 testing, + ranking procedure, tests, production deployment, report and demo.
- [ ] Milestone documents not yet in docs/; requested from user.

Do not restart the project or recreate the database. The backend connection is already working.

## 5. Current repository layout

```text
encore/
├── .venv/                 # local only
├── .env                   # local secrets, never commit (no .env.example)
├── .gitignore
├── app.py                 # create_app(): Config, CSRFProtect, registers blueprints; port 5001
├── config.py              # SECRET_KEY + cookie settings, Config.validate()
├── db.py                  # get_db_connection + query_all/query_one/execute/transaction
├── CLAUDE.md
├── README.md
├── requirements.txt
├── database/
│   ├── queries.sql
│   └── constraints.sql    # UNIQUE constraints (applied as root 2026-11-24)
├── routes/
│   ├── __init__.py
│   ├── main.py            # / and site-wide error handlers
│   ├── auth.py            # /register, /login (placeholders)
│   ├── concerts.py        # /artists (JSON), /concerts (placeholder)
│   ├── attendance.py      # /my-concerts (placeholder)
│   ├── wishlist.py        # /wishlist (placeholder)
│   └── social.py          # /users/<int:user_id> (placeholder)
├── templates/
│   ├── base.html          # Bootstrap layout, nav, flash messages, csrf meta
│   ├── index.html
│   ├── coming_soon.html   # temporary page for unbuilt routes
│   └── error.html
└── static/css/style.css
```

Inspect the actual repository before assuming these files are unchanged. docs/ has not been added yet. Existing ignore rules include .env, .env.*, !.env.example, .vscode/, *.session.sql, .DS_Store, application_default_credentials.json, .venv/, __pycache__/ and *.pyc. Verify secrets are not tracked or present in Git history.

## 6. Local development and database connectivity

- GCP project: Encore (`encore-512220`)
- Cloud SQL instance: `encore-4750`
- Region: `us-east4`
- Instance connection name: `encore-512220:us-east4:encore-4750`
- Database: `encore` (lowercase)
- Application DB account: `encore_app`
- Administrative DB account: `root` (never use for app runtime)

Mac setup for teammates, if not already completed:

```bash
brew install cloud-sql-proxy
brew install --cask gcloud-cli
gcloud auth application-default login
cloud-sql-proxy encore-512220:us-east4:encore-4750
```

Keep the proxy running in a separate terminal. Each developer needs their own authorized Google credentials and approved database credentials. Do not share ADC files or root passwords. SQLTools connects to 127.0.0.1:3306 through the proxy; local SSL can be disabled for the loopback connection because the proxy encrypts its connection to Cloud SQL.

In another terminal, from the repo root:

```bash
python3 -m venv .venv  # only if not already created
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` by hand if missing (there is no .env.example) and fill in credentials privately. Do not overwrite an existing .env.

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=encore
DB_USER=encore_app
DB_PASSWORD=your_password_here
SECRET_KEY=generate_with_secrets_token_hex_32
```

Generate SECRET_KEY with `python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" >> .env` (ensure .env ends with a newline first, or the key is appended onto the previous line). Optional: `SESSION_COOKIE_SECURE=true` in production. Never print or commit real credentials.

Run the app with `python app.py` and open http://127.0.0.1:5001. Port 5000 is taken by macOS AirPlay Receiver (returns "HTTP ERROR 403 Access denied"). Production will need separate Cloud SQL connectivity and secret configuration.

Installed packages: flask, flask-login, flask-wtf, mysql-connector-python, python-dotenv, gunicorn. requirements.txt is the authoritative dependency list.

## 7. Existing working code (Phase 2 foundation, 2026-11-24)

Read the files directly; summary of conventions:

- `db.get_db_connection()` is unchanged from the original working version.
- Routes use the helpers, always with `%s` placeholders and a params tuple:
  - `query_all(sql, params)` → list of dicts; `query_one(sql, params)` → dict or None.
  - `execute(sql, params)` → rowcount; commits, rolls back on error. Rowcount 0 on an ownership-scoped UPDATE/DELETE means "not found / not yours".
  - `with transaction() as cursor:` for multi-statement all-or-nothing writes (ranking reorder); `cursor.lastrowid` for new IDs.
- `app.py` exposes both `create_app()` and a module-level `app` (for `python app.py` and `gunicorn app:app`).
- New features go in the owning blueprint under `routes/`; templates extend `base.html` and use `url_for("blueprint.function")`. Forms must include `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`. Use `flash(msg, "success"|"danger"|"warning"|"info")`.
- Tested 2026-11-24: all routes 200, /artists returns Coldplay/The Beatles/Rick Astley, 404/500 pages leak no traceback, tokenless POST → 400, Jinja escapes `<script>`, 50 failing queries leak no connections. `execute`/`transaction` not yet exercised with real writes (first use: Phase 3 registration).
- Debug mode is local only.

## 8. Database schema — Milestone 2

The following 11 tables were documented and implemented in Milestone 2. PKs are listed explicitly; verify actual constraints, types and indexes with SHOW TABLES, DESCRIBE and SHOW CREATE TABLE before development.

| Table | Columns | Primary key |
|---|---|---|
| user | user_id, username, email, password_hash, display_name, created_at, home_city, home_state | user_id |
| venue | venue_id, name, phone, capacity, street_address, city, state, zip_code | venue_id |
| artist | artist_id, name, mbid | artist_id |
| band | artist_id, formed_year | artist_id |
| solo_artist | artist_id, birth_year | artist_id |
| artist_genre | artist_id, genre | artist_id, genre |
| event | event_id, event_date, tour_name, ticket_price_usd, artist_id, venue_id | event_id |
| setlist_song | event_id, position, song_title, is_encore | event_id, position |
| attended | user_id, event_id, rank_position, notes, attended_with, seat_section, created_at | user_id, event_id |
| wishlist | user_id, event_id, added_at | user_id, event_id |
| follows | follower_id, followee_id, created_at | follower_id, followee_id |

Foreign keys: band, solo_artist and artist_genre reference artist; event references artist and venue; setlist_song references event; attended and wishlist reference user and event; both follows IDs reference user.

Milestone 2 reports 394 total records, including attended (100), setlist_song (91), wishlist (75), follows (75). Artist and genre data came from MusicBrainz, event/setlist data from setlist.fm, venue and approximate price data from public information; user, follows, wishlist and attended data are synthetic. Dataset focuses primarily on Coldplay. These are milestone counts, not freshly verified live counts.

### Schema discrepancies and checks

- Milestone 1 decomposed venue into venue and zip_code because zip_code determines city/state. Milestone 2 uses the original 11-table schema with city/state in venue. Final rubric requires all previously normalized tables to be used. Discuss and resolve this discrepancy with the team/instructor before changing the schema.
- Milestone 1 assumes US venues, but Milestone 2 includes a Sydney filter example. Verify actual venue data and decide how to reconcile this; do not silently remove records.
- Milestone 2 CREATE TABLE statements do not declare all uniqueness, NOT NULL or CHECK constraints implied by Milestone 1. Verify the live schema; do not assume those constraints exist.
- Existing synthetic password hashes may not be valid login credentials. Test using newly registered accounts; do not reset existing accounts without approval.

### Live schema review results (read-only, 2026-11-24, as encore_app)

- MySQL 8.0.46-google. All 11 tables present with documented PKs/FKs. Live counts total 394: artist 3, artist_genre 9, attended 100, band 2, event 8, follows 75, setlist_song 91, solo_artist 1, user 25, venue 5, wishlist 75.
- Grants confirmed: `GRANT SELECT, INSERT, UPDATE, DELETE ON encore.* TO encore_app@%` only. (2026-11-24: plus EXECUTE on procedure updateConcertRanking.)
- No CHECK constraints (checkRank / checkTicketPrice NOT applied). No triggers. `updateConcertRanking` does NOT exist (SHOW PROCEDURE STATUS as root returned no rows).
- UNIQUE constraints were absent; added 2026-11-24 by user as root: uq_user_username, uq_user_email, uq_artist_mbid, uq_event_artist_venue_date. UNIQUE(user_id, rank_position) intentionally not added (would break row-by-row rank reordering). Collation utf8mb3_general_ci → case-insensitive uniqueness.
- All 5 venues are non-US (Vienna, Dusseldorf, Décines-Charpieu, Singapore, Sydney). Milestone 1 US rules (rule 9) fit none of them. Unresolved; team/instructor decision.
- All 8 events are in the past (2024-01-23 to 2024-11-07); no upcoming events. All 75 wishlist rows reference past events, conflicting with rule 4. Unresolved.
- Every event has >10 attendees (avg 12.5, max 13), so the HAVING >10 query returns all 8 events.
- Sampled user.password_hash values are NULL; seeded users cannot log in.
- Data satisfies rules 1, 2, 3, 4 (attended), 5, 7: no self-follows, no band/solo overlap, no duplicate events, ranks consecutive 1..N.
- Most non-key columns are nullable; tables use utf8mb3 (no emoji).

## 9. Milestone 1 business rules

1. An event is one artist at one venue on one date; co-headliners are separate events.
2. Each user can log an event only once.
3. Rankings are per user, consecutive 1 through N, without gaps or repeats.
4. Only past events can be logged as attended; upcoming events can only be wishlisted.
5. No self-following.
6. Artists, venues and events are shared. Deleting attendance never deletes shared entities.
7. An artist is either a band or a solo artist, never both.
8. MBID is unique when present; manually added artists may lack one.
9. Venues are assumed US-based: two-letter state, five-digit ZIP, ten-digit phone (see discrepancy above).
10. Setlist positions start at 1; is_encore identifies encore songs.
11. Derived attributes such as total_shows and log_count are computed, not stored.

Milestone 1 also identifies username/email as candidate keys, (artist_id, venue_id, event_date) as an event candidate key, and (user_id, rank_position) as an attendance candidate key. Verify enforcement and propose safe fixes only with approval.

## 10. Mandatory Milestone 2 SQL checklist and original examples

Milestone 2 contains ten SQL sections. Table creation and initial inserts are already implemented. All 31 planned operations/features below must be accounted for in the final application; the original examples are reference SQL, NOT a script to execute against the live database. Replace hardcoded IDs, values and search strings with validated parameters. Use authenticated user IDs for mutations. Track completion only after integration and testing.

### 1. Create tables (implemented)

- [x] All 11 tables listed in section 8 were created in the milestone. Verify live schema; do not recreate them.

### 2. Insert data (implemented and planned)

- [x] Initial dataset populated.
- [x] Register new user (routes/auth.py register, tested 2026-11-24).
- [x] Record attended concert (routes/attendance.py log; user picks rank, INSERT...SELECT enforces past-only rule 4).
- [x] Add concert to wishlist (routes/wishlist.py add; INSERT...SELECT enforces upcoming-only rule 4).
- [x] Follow another user (routes/social.py follow; INSERT...SELECT blocks self-follow, rule 5).

### 3. SELECT and JOIN (planned)

- [x] Browse concerts with artist and venue information (routes/concerts.py concert_list).
- [x] View concert setlist ordered by position (routes/concerts.py concert_detail).
- [x] View user's attended concerts and rankings (routes/attendance.py my_concerts).
- [x] View user's wishlist (routes/wishlist.py wishlist).
- [x] View user profile (routes/social.py profile; never selects email/password_hash).
- [x] View users someone follows (routes/social.py following).
- [x] View user's followers (routes/social.py followers).

### 4. Update data (planned)

- [x] Update profile: display_name, home_city, home_state (routes/social.py edit_profile; state dropdown).
- [x] Update concert review: notes, attended_with (+ seat_section) (routes/attendance.py edit).
- [x] Update concert ranking (routes/attendance.py _move_rank / rerank; transaction + SELECT ... FOR UPDATE shifts others; final single-row UPDATE to be swapped for CALL updateConcertRanking in Phase 5).

### 5. Delete data (planned)

- [x] Remove concert from wishlist (routes/wishlist.py remove).
- [x] Remove attended concert (routes/attendance.py remove; ranks below shift up in same transaction).
- [x] Unfollow another user (routes/social.py unfollow).

### 6. Search, filter and sort (planned)

- [x] Search by artist with LIKE (wildcards escaped).
- [x] Filter by city.
- [x] Filter by genre using artist_genre.
- [x] Filter by maximum ticket price.
- [x] Sort by date descending (allowlisted SORT_OPTIONS).
- [x] Sort by price ascending.

### 7. Aggregation and GROUP BY (planned)

- [x] Count users attending each concert (LEFT JOIN, COUNT, GROUP BY) (routes/concerts.py trending; also per-concert counts on detail page).
- [x] Count users wishlisting each concert (LEFT JOIN, COUNT, GROUP BY) (routes/concerts.py trending).
- [x] Find concerts attended by more than 10 users (HAVING) (trending 'Big crowds'; milestone query kept as derived table).

### 8. Subqueries (planned)

- [x] Find users who attended the same concerts using IN; exclude current user (routes/social.py profile 'Fans who were also there', LIMIT 12).
- [x] Find concerts with above-average attendance using nested subquery, AVG, COUNT, GROUP BY, HAVING (trending; average shown on page).

### 9. CHECK constraints (planned; verified NOT present in live DB 2026-11-24)

- [x] checkRank: rank_position >= 1 (applied by user as root 2026-11-24, database/procedures.sql; verified errno 3819 on violation).
- [x] checkTicketPrice: ticket_price_usd >= 0 (applied 2026-11-24).

The original milestone explicitly notes these checks permit NULL because the columns allow NULL. Do not claim they enforce NOT NULL.

### 10. Stored procedure (planned; verified NOT present in live DB 2026-11-24; encore_app will need GRANT EXECUTE on it)

- [x] updateConcertRanking(userID, eventID, newRank) created by user as root 2026-11-24 (no DELIMITER; single-statement body). GRANT EXECUTE ON PROCEDURE encore.updateConcertRanking TO 'encore_app'@'%' applied (SHOW GRANTS screenshot taken). Called from routes/attendance.py _move_rank inside the reorder transaction.

The procedure updates only the specified attendance row. The application handles reordering other affected rankings separately. Use a transaction for the entire operation, handle concurrent changes to the same user's rankings, and avoid transient uniqueness violations if a unique rank constraint exists. Grant narrowly scoped EXECUTE only if needed. Verify procedure and constraint existence before proposing changes.

### Original SQL examples from Milestone 2

The following reproduces the SQL command examples from sections 2–10, with whitespace normalized. They are documentation, not commands to run automatically.

```sql
-- Register a new user
INSERT INTO user
(username, email, password_hash, display_name, home_city, home_state)
VALUES
('concertfan', 'concertfan@example.com', 'hashed_password',
'Concert Fan', 'Charlottesville', 'VA');

-- Record an attended concert
INSERT INTO attended
(user_id, event_id, rank_position, notes, attended_with, seat_section)
VALUES
(1, 8, 5, 'Amazing concert', 'Friends', 'Floor');

-- Add a concert to a wishlist
INSERT INTO wishlist (user_id, event_id)
VALUES (1, 8);

-- Follow another user
INSERT INTO follows (follower_id, followee_id)
VALUES (1, 5);

-- Browse concerts with artist and venue information
SELECT event.event_id, artist.name AS artist_name,
    venue.name AS venue_name, venue.city,
    event.event_date, event.ticket_price_usd
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue ON event.venue_id = venue.venue_id
ORDER BY event.event_date;

-- View a concert setlist
SELECT position, song_title, is_encore
FROM setlist_song
WHERE event_id = 1
ORDER BY position;

-- View a user's attended concerts and rankings
SELECT artist.name, venue.name, event.event_date,
    attended.rank_position, attended.notes
FROM attended
JOIN event ON attended.event_id = event.event_id
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue ON event.venue_id = venue.venue_id
WHERE attended.user_id = 1
ORDER BY attended.rank_position;

-- View a user's wishlist
SELECT artist.name, event.event_date, venue.name
FROM wishlist
JOIN event ON wishlist.event_id = event.event_id
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue ON event.venue_id = venue.venue_id
WHERE wishlist.user_id = 1;

-- View a user profile
SELECT username, display_name, home_city, home_state
FROM user
WHERE user_id = 1;

-- View users someone follows
SELECT user.username, user.display_name
FROM follows
JOIN user ON follows.followee_id = user.user_id
WHERE follows.follower_id = 1;

-- View a user's followers
SELECT user.username, user.display_name
FROM follows
JOIN user ON follows.follower_id = user.user_id
WHERE follows.followee_id = 1;

-- Update profile information
UPDATE user
SET display_name = 'Concert Lover',
  home_city = 'Richmond',
  home_state = 'VA'
WHERE user_id = 1;

-- Update a concert review
UPDATE attended
SET notes = 'One of my favorite concerts!',
  attended_with = 'Family'
WHERE user_id = 1 AND event_id = 1;

-- Update a concert ranking
UPDATE attended
SET rank_position = 2
WHERE user_id = 1 AND event_id = 1;

-- Remove a concert from a wishlist
DELETE FROM wishlist
WHERE user_id = 1 AND event_id = 2;

-- Remove an attended concert
DELETE FROM attended
WHERE user_id = 1 AND event_id = 3;

-- Unfollow another user
DELETE FROM follows
WHERE follower_id = 1 AND followee_id = 2;

-- Search concerts by artist
SELECT event.event_id, artist.name, event.event_date
FROM event
JOIN artist ON event.artist_id = artist.artist_id
WHERE artist.name LIKE '%Coldplay%';

-- Filter concerts by city
SELECT event.event_id, artist.name, venue.city
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue ON event.venue_id = venue.venue_id
WHERE venue.city = 'Sydney';

-- Filter concerts by genre
SELECT DISTINCT event.event_id, artist.name
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN artist_genre ON artist.artist_id = artist_genre.artist_id
WHERE artist_genre.genre = 'pop rock';

-- Filter concerts by ticket price
SELECT event_id, event_date, ticket_price_usd
FROM event
WHERE ticket_price_usd <= 75;

-- Sort concerts by date
SELECT event_id, event_date, tour_name
FROM event
ORDER BY event_date DESC;

-- Sort concerts by ticket price
SELECT event_id, event_date, ticket_price_usd
FROM event
ORDER BY ticket_price_usd ASC;

-- Count users who attended each concert
SELECT event.event_id, artist.name,
    COUNT(attended.user_id) AS attendance_count
FROM event
JOIN artist ON event.artist_id = artist.artist_id
LEFT JOIN attended ON event.event_id = attended.event_id
GROUP BY event.event_id, artist.name
ORDER BY attendance_count DESC;

-- Count users who wishlisted each concert
SELECT event.event_id, artist.name,
    COUNT(wishlist.user_id) AS wishlist_count
FROM event
JOIN artist ON event.artist_id = artist.artist_id
LEFT JOIN wishlist ON event.event_id = wishlist.event_id
GROUP BY event.event_id, artist.name
ORDER BY wishlist_count DESC;

-- Find concerts attended by more than 10 users
SELECT event_id, COUNT(user_id) AS attendance_count
FROM attended
GROUP BY event_id
HAVING COUNT(user_id) > 10;

-- Find users who attended the same concerts
SELECT DISTINCT user.user_id, user.username
FROM user
JOIN attended ON user.user_id = attended.user_id
WHERE attended.event_id IN (
    SELECT event_id
    FROM attended
    WHERE user_id = 1
)
AND user.user_id <> 1;

-- Find concerts with above-average attendance
SELECT event_id, COUNT(user_id) AS attendance_count
FROM attended
GROUP BY event_id
HAVING COUNT(user_id) > (
     SELECT AVG(concert_count)
     FROM (
       SELECT COUNT(user_id) AS concert_count
       FROM attended
       GROUP BY event_id
     ) AS concert_counts
);

ALTER TABLE attended
ADD CONSTRAINT checkRank
CHECK (rank_position >= 1);

ALTER TABLE event
ADD CONSTRAINT checkTicketPrice
CHECK (ticket_price_usd >= 0);

DELIMITER $$
CREATE PROCEDURE updateConcertRanking(
    IN userID INT,
    IN eventID INT,
    IN newRank INT
)
UPDATE attended
SET rank_position = newRank
WHERE user_id = userID
AND event_id = eventID;
$$
DELIMITER ;

CALL updateConcertRanking(1, 1, 2);
```

## 11. Security requirements

### Database-level security — already configured

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON encore.* TO 'encore_app'@'%';
SHOW GRANTS FOR 'encore_app'@'%';
```

The app account has CRUD privileges scoped to encore and no administrative/schema privileges in the verified grants. Root is for administration only. The application account represents the backend, not separate individual end-user database accounts. End-user ownership restrictions are enforced in application code. Keep the SHOW GRANTS screenshot for the report. Review whether table-specific grants would further reduce privileges; do not change them without approval. If necessary, an administrator may grant EXECUTE on the specific ranking procedure. Document actual GRANT/REVOKE commands used; do not claim unexecuted commands were applied.

### Application-level security — pending

- Hash passwords with Werkzeug generate_password_hash and verify with check_password_hash.
- Flask-Login for session-based authentication; Flask-WTF for CSRF protection on state-changing requests.
- Parameterized SQL everywhere; allowlist dynamic sort columns/directions.
- Validate input server-side; handle duplicate accounts, invalid dates, IDs and ranks.
- Use current authenticated user ID, not an untrusted form user ID, for private records.
- Check ownership before updates/deletes. Never expose password_hash in UI or API.
- Use POST for mutations, safe redirects, escaped Jinja templates, secure production cookie settings and HTTPS.
- Use per-request database connections, close cursors/connections even on errors, commit successful writes and roll back failed transactions.
- Do not expose stack traces, credentials or raw database errors to end users.

Example parameterization:

```python
cursor.execute("SELECT user_id, password_hash FROM user WHERE email = %s", (email,))
```

Verify database uniqueness enforcement before relying on application-only duplicate checks under concurrency.

## 12. Final grading rubric (verified against final instructions)

Total 200 points + up to 10 GCP extra credit.

### Application — 155 points

| Requirement | Points |
|---|---:|
| At least 10 different normalized tables designed in previous milestones | 10 |
| All proposed functionality | 5 |
| Dynamic behaviors | 5 |
| Retrieve data | 15 |
| Add data | 15 |
| Update data | 15 |
| Delete data | 15 |
| At least one of sorting, searching/filtering, exporting, importing | 25 |
| Multiple simultaneous users without interference | 15 |
| Returning users can access/retrieve/manipulate existing data | 15 |
| Database-level security | 10 |
| Application-level security | 10 |
| Total | 155 |

All previously normalized tables must be utilized. CRUD must be accessible through the application, not performed manually through SQLTools. A failure to connect/interact with MySQL earns zero for the application portion. Use the submitted version in the demo; modifications after the deadline are not allowed.

### Report — 35 points

- Database design (4): final ER diagram (2), final schema statements (2).
- Database programming (10): database/app hosting and deployment environment (2), complete run/deployment instructions (2), advanced SQL integration and explanation (6).
- Database-level security (8): access control and whether for developers/end users (5), SQL privilege commands (3).
- Application-level security (8): explanation (5), code snippets (3).
- Reflection/peer evaluation (5): individual submission, not part of the group report. All members must complete it.

Include team names/computing IDs, source code and grader access, necessary deployment files, and the report PDF as instructed. Consult original instructions for submission logistics.

### Demo — 10 points

- Clear application demonstration (5).
- Clear explanation of source code, SQL and database interfacing (5).
- Approximately 10 minutes demo plus 5 minutes Q&A; all partners present.

### GCP extra credit — 10 points

- GCP database hosting and use during demo (5); include screenshots.
- GCP app hosting and use during demo (5); submit the deployed URL with source code.

Database hosting is done, app hosting is pending. Do not claim extra credit until deployment and evidence are complete.

## 13. Proposed modular architecture (foundation implemented 2026-11-24; see section 5 for actual layout)

```text
encore/
├── app.py
├── db.py
├── config.py
├── CLAUDE.md
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── database/
│   ├── queries.sql
│   └── procedures.sql
├── docs/
├── routes/
│   ├── __init__.py
│   ├── auth.py
│   ├── concerts.py
│   ├── attendance.py
│   ├── wishlist.py
│   └── social.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── concerts.html
│   ├── concert_detail.html
│   ├── my_concerts.html
│   ├── wishlist.html
│   └── profile.html
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   └── images/
└── tests/
```

Use Flask Blueprints for modular team work and Jinja template inheritance for shared navigation. Keep SQL near the feature or in simple reusable query modules. This layout is a recommendation, not an assignment requirement. Do not create empty files unnecessarily or implement all features at once.

## 14. Feature-to-table and SQL mapping

| Page/feature | Tables and operations |
|---|---|
| Register/login | user; INSERT, SELECT, password hashing |
| Discover | event, artist, venue, artist_genre; joins, LIKE, filters, sorting |
| Concert detail | event, artist, venue, setlist_song, band, solo_artist; subtype details, setlist, popularity counts |
| My concerts | attended, event, artist, venue; CRUD, reviews, ranking procedure and transactions |
| Wishlist | wishlist, event, artist, venue; insert/read/delete |
| Profile/social | user, follows, attended; profile update, follow/unfollow, followers/following, shared concerts subquery |
| Trending section (suggested) | event, artist, attended, wishlist; counts, HAVING >10, above-average attendance |

Ensure band and solo_artist are meaningfully displayed rather than left unused. A trending section can live on Discover rather than needing a separate page. Verify the zip_code normalization issue before finalizing the mapping. Keep original >10 and above-average query semantics; if the current data produces no rows, display an empty state and test with approved fixtures rather than changing the requirement silently.

## 15. Proposed team division (not finalized)

- Developer 1: shared foundation, authentication, navigation, security, deployment.
- Developer 2: discovery, search/filter/sort, artist/venue details, setlists and popularity queries.
- Developer 3: attendance, reviews, ranking, wishlist, profiles and following.

All teammates contribute to SQL, tests, documentation and demo. Agree on shared interfaces and Git branches before parallel work. Avoid editing the same shared files simultaneously.

## 16. Development roadmap

### Phase 1 — infrastructure (complete except verification items)

Working GitHub, GCP MySQL, proxy, virtual environment, Flask, dependencies, restricted user, environment variables, backup and live /artists test. Verify latest push and backup status. Independent export deferred.

### Phase 2 — shared foundation (next)

- Inspect repository and original milestones.
- Verify live schema read-only, including constraints, stored procedures and table counts.
- Flag discrepancies and agree on plan before modifications.
- Set up modular routes and shared base template/navigation with Bootstrap.
- Configure secret key and CSRF protection.
- Preserve and retest /artists connectivity.
- Document teammate setup and agree on work division.

### Phase 3 — authentication

Registration, password hashing, login/logout, session persistence, protected routes, validation, duplicate handling, returning-user tests.

### Phase 4 — core features

Implement all Milestone 2 CRUD, retrieval, search/filter/sort, setlists, reviews, ranking, wishlist, profile and social operations. Use all normalized tables meaningfully. Test each feature incrementally.

### Phase 5 — advanced SQL and integrity

Integrate all aggregation and subquery examples; verify/add approved CHECK constraints and ranking stored procedure. Handle rank insertion, reordering and deletion transactionally. Confirm procedure privileges and business rules. Maintain a rubric-to-feature checklist.

### Phase 6 — testing

Test CRUD, search/filter/sort, all advanced queries, concurrent users in separate browsers, returning users after logout/login, authorization, CSRF, SQL injection, invalid input, duplicate data, rollback and ranking consistency. Use approved test records; do not destroy shared milestone data. Test empty results and errors.

### Phase 7 — deployment

Configure Gunicorn and Cloud Run with the correct PORT, production Cloud SQL connection (e.g. Cloud SQL Unix socket or supported connector), runtime service account with Cloud SQL Client access, and secrets via Secret Manager or secure environment configuration. Adapt db.py as necessary with approval. Do not assume localhost proxy exists inside Cloud Run. Disable debug, test deployed URL with shared database, capture evidence. Document exact deployment steps and dependencies.

### Phase 8 — final deliverables

Finalize ER diagram/schema, advanced SQL discussion with UI mappings, actual privilege commands, security snippets, deployment instructions, screenshots, URL and repository access. Back up code and database. Prepare demo and ensure all teammates can explain code and SQL. Complete individual evaluations.

## 17. Instructions for Claude Code

1. Read this file and original milestone/rubric documents; inspect the repository first.
2. Start with a plan and wait for approval before implementing changes.
3. Work step by step; explain which files change, why, and how to test them. The user prefers one manageable step at a time.
4. Do not recreate/reset the database, drop tables, truncate data, run sample DML, or modify live schema/procedures/grants without explicit approval.
5. Never read out, print, commit or hardcode credentials. Use .env placeholders in documentation.
6. Reuse existing working database connection. Preserve functionality when refactoring.
7. Prefer explicit parameterized SQL, simple Flask/Jinja architecture and reusable code.
8. Use authenticated identity, authorization, CSRF, password hashing and transactions as appropriate.
9. Verify live constraints and stored procedures rather than assuming milestone plans are implemented.
10. Prioritize original milestone commitments and the rubric over optional features.
11. Do not silently reconcile conflicting schema/business rules; flag them and ask.
12. Test each feature before marking it complete; report blockers and limitations honestly.
13. Do not commit/push or deploy without approval. Keep Git changes small and reviewable.
14. Update this file and README as progress is confirmed, maintaining a checklist of requirements.
15. Keep code understandable for the team and the final oral demonstration.

## 18. Immediate next task

Phases 2 and 3 are complete (2026-11-24). Next: Phase 4 core features. Private routes must use @login_required and `current_user.id` (never a user_id from a form). Reuse templates/_form_helpers.html render_field and constants.US_STATE_CHOICES. Propose the plan, wait for approval, then implement one small step at a time and let the user test before continuing.

Open items to raise with the user/team: milestone documents for docs/; non-US venues vs rule 9 and zip_code normalization; no upcoming events for wishlist demo; CHECK constraints and ranking procedure (Phase 5); README still tells teammates to use root in SQLTools.

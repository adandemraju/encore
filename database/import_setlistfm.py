"""Import a sample of real US concerts (2020+) from setlist.fm + MusicBrainz.

Usage (from the repo root, venv active, Cloud SQL proxy running):

    python database/import_setlistfm.py           # dry run: fetch + write SQL for review
    python database/import_setlistfm.py --apply   # run the REVIEWED SQL file in one transaction

Dry run only READS the database (to skip artists/venues/events that already exist).
--apply executes database/import_setlistfm.sql exactly as written, as encore_app,
all-or-nothing. Review that file before applying.

Data sources: setlist.fm API (events, venues, setlists, encore flags; needs
SETLISTFM_API_KEY in .env) and MusicBrainz (band vs solo, formed/birth year,
genres). Ticket prices are not available from either API and are left NULL.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent           # database/
ROOT = HERE.parent                                # repo root (for db.py and .env)
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from db import query_all, transaction  # noqa: E402

SQL_FILE = HERE / "import_setlistfm_output.sql"   # git-ignored; its contents are step 3 of 02_load_data.sql
SHOWS_PER_TOUR = 5
MAX_PAGES = 4                    # 20 setlists per page
USER_AGENT = "EncoreClassProject/0.1 (CS 4750 student project)"

# (artist name as on setlist.fm, tour name as on setlist.fm)
TOURS = [
    ("Taylor Swift", "The Eras Tour"),
    ("Beyoncé", "Renaissance World Tour"),
    ("Harry Styles", "Love On Tour"),
    ("The Weeknd", "After Hours Til Dawn"),
    ("Coldplay", "Music of the Spheres"),
    ("Metallica", "M72 World Tour"),
    ("Foo Fighters", "Everything or Nothing at All"),
    ("Arctic Monkeys", "The Car"),
    ("Olivia Rodrigo", "GUTS World Tour"),
    ("SZA", "SOS"),
    ("Billie Eilish", "HIT ME HARD AND SOFT"),
    ("Sabrina Carpenter", "Short n' Sweet Tour"),
    ("Bad Bunny", "World's Hottest Tour"),
    ("Drake", "It's All a Blur Tour"),
    ("Travis Scott", "Circus Maximus Tour"),
    # Grand National Tour is listed as the joint act "Kendrick Lamar & SZA"; co-headliners
    # must be separate events (rule 1), so use Kendrick's solo tour instead.
    ("Kendrick Lamar", "The Big Steppers"),
]


# ---------------------------------------------------------------- HTTP helpers

_last_call = {}


def _get_json(url, headers, min_interval):
    """GET JSON with simple per-host rate limiting (setlist.fm ~2/s, MusicBrainz 1/s)."""
    host = urllib.parse.urlsplit(url).netloc
    wait = _last_call.get(host, 0) + min_interval - time.time()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={**headers, "User-Agent": USER_AGENT,
                                                "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                _last_call[host] = time.time()
                return json.load(resp)
        except urllib.error.HTTPError as err:
            _last_call[host] = time.time()
            if err.code == 404:
                return None
            if err.code in (429, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise


def setlistfm(path, **params):
    key = os.environ.get("SETLISTFM_API_KEY")
    if not key:
        sys.exit("SETLISTFM_API_KEY is missing from .env")
    url = f"https://api.setlist.fm/rest/1.0/{path}?{urllib.parse.urlencode(params)}"
    return _get_json(url, {"x-api-key": key}, min_interval=0.6)


def musicbrainz_artist(mbid):
    url = f"https://musicbrainz.org/ws/2/artist/{mbid}?inc=genres&fmt=json"
    return _get_json(url, {}, min_interval=1.1)


# ---------------------------------------------------------------- data shaping

def parse_show(s):
    """setlist.fm setlist JSON -> our event/venue/setlist shape, or None if unusable."""
    city = s["venue"]["city"]
    if city.get("country", {}).get("code") != "US":
        return None
    state = city.get("stateCode") or ""
    if len(state) != 2:
        return None
    date = datetime.strptime(s["eventDate"], "%d-%m-%Y")
    if date >= datetime.now():
        return None  # rule 4: imported shows must be in the past

    songs, position = [], 0
    for st in s.get("sets", {}).get("set", []):
        is_encore = 1 if st.get("encore") else 0
        for song in st.get("song", []):
            title = (song.get("name") or "").strip()
            if not title or song.get("tape"):
                continue  # skip blanks and recorded intros/tapes
            position += 1
            songs.append((position, title[:255], is_encore))
    if len(songs) < 5:
        return None  # need a real setlist

    return {
        "date": date.strftime("%Y-%m-%d 00:00:00"),
        "tour": (s.get("tour") or {}).get("name"),
        "artist_name": s["artist"]["name"],
        "artist_mbid": s["artist"].get("mbid"),
        "venue_name": s["venue"]["name"].strip(),
        "city": city["name"].strip(),
        "state": state.upper(),
        "songs": songs,
    }


def pick_spread(shows, n):
    """Pick n shows spread across the tour (not just the last week of it)."""
    shows = sorted(shows, key=lambda x: x["date"])
    if len(shows) <= n:
        return shows
    step = (len(shows) - 1) / (n - 1)
    return [shows[round(i * step)] for i in range(n)]


def fetch_tour(artist, tour):
    shows, seen = [], set()
    for page in range(1, MAX_PAGES + 1):
        data = setlistfm("search/setlists", artistName=artist, tourName=tour,
                         countryCode="US", p=page)
        if not data or not data.get("setlist"):
            break
        for s in data["setlist"]:
            if s["artist"]["name"].lower() != artist.lower():
                continue  # skip joint acts / other artists (rule 1)
            show = parse_show(s)
            if show and (show["venue_name"], show["date"]) not in seen:
                seen.add((show["venue_name"], show["date"]))
                shows.append(show)
        if page * data.get("itemsPerPage", 20) >= data.get("total", 0):
            break
    return pick_spread(shows, SHOWS_PER_TOUR)


def artist_details(mbid):
    """Band vs solo, formed/birth year, top genres from MusicBrainz."""
    mb = musicbrainz_artist(mbid) if mbid else None
    if not mb:
        return {"kind": "solo", "year": None, "genres": []}
    begin = (mb.get("life-span") or {}).get("begin") or ""
    year = int(begin[:4]) if begin[:4].isdigit() else None
    kind = "solo" if mb.get("type") == "Person" else "band"
    genres = sorted(mb.get("genres") or [], key=lambda g: -g.get("count", 0))
    return {"kind": kind, "year": year,
            "genres": [g["name"].lower()[:255] for g in genres[:4]]}


# ---------------------------------------------------------------- SQL writing

def lit(value):
    """SQL literal. Only used to write the review file; values come from the APIs."""
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace("'", "''").replace("\n", " ").replace("\r", " ")
    return f"'{text}'"


def artist_ref(a):
    if a.get("artist_id"):          # already in the database: use its id directly
        return str(a["artist_id"])
    if a["mbid"]:
        return f"(SELECT artist_id FROM artist WHERE mbid = {lit(a['mbid'])})"
    return f"(SELECT artist_id FROM artist WHERE name = {lit(a['name'])} LIMIT 1)"


def venue_ref(v):
    return (f"(SELECT venue_id FROM venue WHERE name = {lit(v[0])} AND city = {lit(v[1])} "
            f"ORDER BY venue_id LIMIT 1)")


def dry_run():
    existing_artists = query_all("SELECT artist_id, name, mbid FROM artist")
    by_mbid = {a["mbid"]: a for a in existing_artists if a["mbid"]}
    by_name = {a["name"].lower(): a for a in existing_artists}
    existing_venues = {(v["name"], v["city"]) for v in query_all("SELECT name, city FROM venue")}
    # Note: events of a known artist whose stored mbid differs won't match here, but
    # the UNIQUE (artist_id, venue_id, event_date) key still blocks real duplicates.
    existing_events = {(e["mbid"], e["vname"], e["city"], e["d"]) for e in query_all(
        "SELECT artist.mbid, venue.name AS vname, venue.city, "
        "DATE_FORMAT(event.event_date, '%Y-%m-%d 00:00:00') AS d "
        "FROM event JOIN artist USING (artist_id) JOIN venue USING (venue_id)")}

    artists, venues, events, report = {}, {}, [], []
    for artist, tour in TOURS:
        print(f"  {artist} – {tour} ...", end=" ", flush=True)
        shows = fetch_tour(artist, tour)
        print(f"{len(shows)} shows")
        report.append((artist, tour, len(shows)))
        for show in shows:
            mbid = show["artist_mbid"]
            if mbid not in artists:
                known = by_mbid.get(mbid) or by_name.get(show["artist_name"].lower())
                artists[mbid] = {"name": show["artist_name"], "mbid": mbid,
                                 "new": known is None,
                                 "artist_id": known["artist_id"] if known else None,
                                 **(artist_details(mbid) if known is None else {})}
            vkey = (show["venue_name"], show["city"])
            if vkey not in existing_venues:
                venues[vkey] = show["state"]
            if (mbid, show["venue_name"], show["city"], show["date"]) in existing_events:
                continue
            events.append(show)

    lines = [
        "-- Generated by database/import_setlistfm.py on " + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "-- Source: setlist.fm API (events, venues, setlists) + MusicBrainz (artist type, year, genres).",
        "-- Real US concerts 2020+. ticket_price_usd is NULL (not available from these APIs).",
        "-- Venue street_address, zip_code, phone, capacity are NULL (not provided by setlist.fm).",
        "-- Apply with: python database/import_setlistfm.py --apply   (one transaction)",
        "-- ONE STATEMENT PER LINE (required by --apply).",
        "",
    ]
    for a in artists.values():
        if not a["new"]:
            continue
        lines.append(f"INSERT INTO artist (name, mbid) VALUES ({lit(a['name'])}, {lit(a['mbid'])});")
        sub = "band (artist_id, formed_year)" if a["kind"] == "band" else "solo_artist (artist_id, birth_year)"
        lines.append(f"INSERT INTO {sub} VALUES ({artist_ref(a)}, {lit(a['year'])});")
        for g in a["genres"]:
            lines.append(f"INSERT INTO artist_genre (artist_id, genre) VALUES ({artist_ref(a)}, {lit(g)});")
    for (name, city), state in venues.items():
        lines.append(f"INSERT INTO venue (name, city, state) VALUES ({lit(name)}, {lit(city)}, {lit(state)});")
    for e in events:
        a = artists[e["artist_mbid"]]
        v = (e["venue_name"], e["city"])
        lines.append(
            "INSERT INTO event (event_date, tour_name, ticket_price_usd, artist_id, venue_id) VALUES "
            f"({lit(e['date'])}, {lit(e['tour'])}, NULL, {artist_ref(a)}, {venue_ref(v)});")
        ev = (f"(SELECT event_id FROM event WHERE artist_id = {artist_ref(a)} "
              f"AND venue_id = {venue_ref(v)} AND event_date = {lit(e['date'])})")
        values = ", ".join(f"({ev}, {p}, {lit(t)}, {enc})" for p, t, enc in e["songs"])
        lines.append(f"INSERT INTO setlist_song (event_id, position, song_title, is_encore) VALUES {values};")

    SQL_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    new_artists = [a for a in artists.values() if a["new"]]
    print("\nSummary")
    for artist, tour, n in report:
        print(f"  {n} shows  {artist} – {tour}")
    print(f"\n  New artists: {len(new_artists)} "
          f"({sum(a['kind'] == 'band' for a in new_artists)} bands, "
          f"{sum(a['kind'] == 'solo' for a in new_artists)} solo)")
    print(f"  New venues:  {len(venues)}")
    print(f"  New events:  {len(events)}")
    print(f"  Setlist songs: {sum(len(e['songs']) for e in events)} "
          f"({sum(s[2] for e in events for s in e['songs'])} encore)")
    print(f"\nWrote {SQL_FILE.relative_to(ROOT)}. Review it, then run with --apply.")


def apply():
    if not SQL_FILE.exists():
        sys.exit("Run the dry run first.")
    statements = [ln for ln in SQL_FILE.read_text(encoding="utf-8").splitlines()
                  if ln.strip() and not ln.lstrip().startswith("--")]
    with transaction() as cursor:
        for stmt in statements:
            cursor.execute(stmt.rstrip(";"))
    print(f"Applied {len(statements)} statements in one transaction.")


if __name__ == "__main__":
    apply() if "--apply" in sys.argv else dry_run()

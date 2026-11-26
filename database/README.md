# Encore database files

The live database is MySQL 8 on Google Cloud SQL (`encore-512220:us-east4:encore-4750`,
database `encore`). Every change made to it after Milestone 2 is kept here as a reviewable
SQL file, so you can see exactly what was run and why.

> **These files have already been applied.** They are a record, not setup steps.
> Do not re-run them against the live database. Several of them delete or renumber rows.

## `schema/`: structure

| File | What it is | Run as |
|---|---|---|
| `schema.sql` | **Final schema**: all 11 tables, keys, constraints and the stored procedure, exported from the live database. Use this for the report. | — (reference only) |
| `constraints.sql` | UNIQUE constraints: username, email, artist MBID, (artist, venue, date) per event | root |
| `procedures.sql` | CHECK constraints `checkRank`, `checkTicketPrice`; procedure `updateConcertRanking`; `GRANT EXECUTE` to `encore_app` | root |
| `event_created_by.sql` | Adds `event.created_by` (FK to `user`, `ON DELETE SET NULL`) so users can edit or delete concerts they added | root |

`encore_app` (the account the web app uses) has only `SELECT, INSERT, UPDATE, DELETE`
on `encore.*` plus `EXECUTE` on `updateConcertRanking`. All schema changes are made by an
administrator as `root`.

## `data/`: dataset changes, in the order they were applied

| # | File | What it did |
|---|---|---|
| 1 | `upcoming_events.sql` | Added 5 **synthetic** 2027 concerts so wishlists (upcoming shows only, rule 4) can be demonstrated |
| 2 | `import_setlistfm.py` → `.sql` | Imported 80 **real** US concerts (16 tours, 2021–2025) with 2,237 setlist songs from the setlist.fm API, plus artist type, years and genres from MusicBrainz |
| 3 | `ticket_prices.sql` | **Approximate** average ticket price per tour, with a source URL for each (Foo Fighters left NULL) |
| 4 | `simulate_activity.sql` | **Synthetic** attendance and wishlists for the 25 Milestone 2 seed users, weighted by home region |
| 5 | `rebalance_popularity.sql` | Removed seed wishlists on past shows (rule 4); added 40 **synthetic** fans (`concertfan26`–`65`) |
| 6 | `us_only.sql` | Made the dataset US-only (rule 9): moved the 2027 shows to US venues, removed Milestone 2's non-US 2024 shows and foreign venues, renumbered rankings |
| 7 | `activity_touchup.sql` | Spread **synthetic** activity timestamps over time and added follows between fans with shared concerts |

### How these were produced
`import_setlistfm.py` calls the setlist.fm and MusicBrainz APIs but only **reads** the
database. It writes `import_setlistfm.sql` for review, and then
`python database/data/import_setlistfm.py --apply` runs that file in **one transaction**,
so it either fully applies or changes nothing. It needs `SETLISTFM_API_KEY` in `.env`.

Files 4, 5 and 7 were generated the same way by one-off Python scripts with fixed random
seeds. Those scripts have been removed; the `.sql` files are the exact record of what ran.
Files 1, 3 and 6 were written by hand and run in SQLTools.

### Where the data comes from
- **Real:** concerts, venues and setlists (setlist.fm); artist type, years and genres (MusicBrainz).
- **Approximate:** ticket prices (Pollstar, Billboard and Touring Data box-office reports; sources are listed in `ticket_prices.sql`).
- **Synthetic:** the `concertfanNN` users (they have no password and cannot log in), their attendance, rankings, reviews, wishlists and follows, and the five 2027 concerts.

# Encore database

MySQL 8 on Google Cloud SQL (`encore-512220:us-east4:encore-4750`), database `encore`.
All of the SQL is in three files, one per stage. Every statement or group of statements has a
comment saying what it does: `-- created …`, `-- loaded …` or `-- used by: …`.

| File | Part | What's inside | Run as |
|---|---|---|---|
| [`01_create_tables.sql`](01_create_tables.sql) | **1. How we created the tables** | The 11 Milestone 2 tables; UNIQUE constraints and `event.created_by` added later; the restricted `encore_app` account and its privileges | root |
| [`02_load_data.sql`](02_load_data.sql) | **2. How we loaded the data** | 8 steps in the order they were applied: Milestone 2 seed data, 2027 concerts, the setlist.fm import, ticket prices, synthetic activity, rebalancing, the US-only fix, timestamps and follows | root |
| [`03_advanced_sql.sql`](03_advanced_sql.sql) | **3. Advanced SQL** | CHECK constraints, the `updateConcertRanking` procedure + `GRANT EXECUTE`, and every advanced query the app runs: joins, search/filter/sort, `GROUP BY`/`HAVING`, nested and `IN` subqueries, `UNION ALL` feed, rule-enforcing `INSERT … SELECT`, transactions with `FOR UPDATE`, `ROW_NUMBER()` | root (sections 1–2); the rest are examples |

Running 01 → 02 → 03 on an empty MySQL 8 server rebuilds the live database's structure,
catalogue and synthetic activity with the same IDs. Accounts and activity that real people
created through the app aren't included.

> **The live database already has all of this.** Don't run these files against it: the
> tables already exist, and parts of 02 delete or renumber rows.

## Database-level security

The web app connects only as **`encore_app`**:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON encore.* TO 'encore_app'@'%';
GRANT EXECUTE ON PROCEDURE encore.updateConcertRanking TO 'encore_app'@'%';
```

It can't create, alter or drop anything. Schema changes are made only by an administrator
as `root`. End users never get database accounts; the app enforces their ownership rules
(see the main README).

## Where the data comes from

- **Real:** concerts, venues and setlists from the setlist.fm API; artist type (band/solo),
  years and genres from MusicBrainz. [`import_setlistfm.py`](import_setlistfm.py) fetched
  them and generated step 3 of `02_load_data.sql`. To re-run it, you need
  `SETLISTFM_API_KEY` in `.env`; it writes `import_setlistfm_output.sql` (git-ignored) for review.
- **Approximate:** ticket prices (Pollstar, Billboard and Touring Data reports; each source is
  cited in step 4).
- **Synthetic:** every `concertfanNN` user (no password, so they can't log in), their
  attendance, rankings, reviews, wishlists and follows, plus the five 2027 concerts.

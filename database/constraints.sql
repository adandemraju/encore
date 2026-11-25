-- Encore: UNIQUE constraints for Milestone 1 candidate keys.
-- Run ONCE as root (encore_app has no ALTER privilege by design).
-- Pre-checked 2026-11-24: no duplicate or NULL values exist in these columns.

-- user: username and email are candidate keys (Milestone 1).
-- Collation utf8mb3_general_ci is case-insensitive, so 'Alice' and 'alice' collide.
ALTER TABLE user
  ADD CONSTRAINT uq_user_username UNIQUE (username),
  ADD CONSTRAINT uq_user_email    UNIQUE (email);

-- artist: MBID unique when present (business rule 8). NULLs are still allowed
-- multiple times, so manually added artists without an MBID still work.
ALTER TABLE artist
  ADD CONSTRAINT uq_artist_mbid UNIQUE (mbid);

-- event: one artist at one venue on one date (business rule 1).
ALTER TABLE event
  ADD CONSTRAINT uq_event_artist_venue_date UNIQUE (artist_id, venue_id, event_date);

-- Intentionally NOT added: UNIQUE (user_id, rank_position) on attended.
-- Reordering ranks shifts several rows one at a time, and MySQL checks
-- uniqueness per row, so a swap would fail mid-update. Rank consistency is
-- enforced in a transaction in application code instead (Phase 5).

-- Verify:
-- SHOW INDEX FROM user;  SHOW INDEX FROM artist;  SHOW INDEX FROM event;

-- Rollback (only if needed):
-- ALTER TABLE user   DROP INDEX uq_user_username, DROP INDEX uq_user_email;
-- ALTER TABLE artist DROP INDEX uq_artist_mbid;
-- ALTER TABLE event  DROP INDEX uq_event_artist_venue_date;

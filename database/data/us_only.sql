-- Encore: make the dataset US-only (business rule 9). Approved by user 2026-11-24.
-- Run as root or encore_app in SQLTools: the whole file, START TRANSACTION through COMMIT.
--
-- 1. Synthetic 2027 events 9-13 move from foreign venues to existing US venues
--    (their 61 wishlist rows stay attached).
-- 2. Milestone 2's eight 2024 Coldplay shows abroad (events 1-8) are deleted with their
--    setlist songs and attendance rows. FKs are NO ACTION, so children go first.
-- 3. Every user's ranks are renumbered 1..N in their existing order (rule 3).
-- 4. The 5 foreign venues (1-5) are deleted once nothing references them.
-- NOTE: this removes original Milestone 2 data; the report must describe it.

START TRANSACTION;

-- 1. Re-point synthetic upcoming shows to US venues (artist/date/price unchanged).
UPDATE event SET venue_id = 76  WHERE event_id = 9;   -- Coldplay 2027-05-15: SoFi Stadium, Inglewood CA
UPDATE event SET venue_id = 74  WHERE event_id = 10;  -- Coldplay 2027-06-12: MetLife Stadium, East Rutherford NJ
UPDATE event SET venue_id = 70  WHERE event_id = 11;  -- Coldplay 2027-07-03: Soldier Field, Chicago IL
UPDATE event SET venue_id = 80  WHERE event_id = 12;  -- Rick Astley 2027-08-21: Madison Square Garden, New York NY
UPDATE event SET venue_id = 114 WHERE event_id = 13;  -- Rick Astley 2027-09-10: Crypto.com Arena, Los Angeles CA

-- 2. Remove the non-US 2024 shows and everything that references them.
DELETE FROM setlist_song WHERE event_id BETWEEN 1 AND 8;
DELETE FROM wishlist     WHERE event_id BETWEEN 1 AND 8;
DELETE FROM attended     WHERE event_id BETWEEN 1 AND 8;
DELETE FROM event        WHERE event_id BETWEEN 1 AND 8;

-- 3. Close rank gaps for every user, keeping their order.
UPDATE attended
JOIN (
    SELECT user_id, event_id,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY rank_position, event_id) AS new_rank
    FROM attended
) AS renumbered
  ON attended.user_id = renumbered.user_id AND attended.event_id = renumbered.event_id
SET attended.rank_position = renumbered.new_rank
WHERE attended.rank_position <> renumbered.new_rank;

-- 4. Delete the foreign venues (guarded: only if no event still uses them).
DELETE FROM venue
WHERE venue_id BETWEEN 1 AND 5
  AND NOT EXISTS (SELECT 1 FROM event WHERE event.venue_id = venue.venue_id);

COMMIT;

-- Verify (expect 0 rows): SELECT * FROM venue WHERE state NOT IN ('AL','AK','AZ','AR','CA','CO','CT','DE','DC','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY');

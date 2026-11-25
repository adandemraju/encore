-- Encore: SYNTHETIC upcoming events for demonstrating the wishlist feature.
-- Milestone 1 rule 4: only upcoming events can be wishlisted, but every existing
-- event is in 2024. These rows are test data, NOT real announced tour dates
-- (document as synthetic in the report, like the Milestone 2 users/attendance).
--
-- Dated in 2027 so they stay "upcoming" through the Dec 2026 deadline, demo and grading.
-- Uses existing artists (1 Coldplay, 3 Rick Astley) and venues (1-5). The Beatles
-- (artist 2) are intentionally excluded: a future Beatles concert is implausible.
-- No setlists: upcoming shows have not happened yet.
--
-- Run ONCE as root (or any account with INSERT). Safe to review first:
-- the UNIQUE (artist_id, venue_id, event_date) constraint rejects accidental re-runs.

START TRANSACTION;

INSERT INTO event (event_date, tour_name, ticket_price_usd, artist_id, venue_id) VALUES
  ('2027-05-15 20:00:00', '2027 World Tour', 95.00, 1, 5),  -- Coldplay, Accor Stadium, Sydney
  ('2027-06-12 20:00:00', '2027 World Tour', 89.50, 1, 1),  -- Coldplay, Ernst Happel Stadion, Vienna
  ('2027-07-03 20:00:00', '2027 World Tour', 92.00, 1, 4),  -- Coldplay, National Stadium, Singapore
  ('2027-08-21 19:30:00', 'Summer 2027 Tour', 65.00, 3, 2), -- Rick Astley, Merkur Spiel-Arena, Dusseldorf
  ('2027-09-10 19:30:00', 'Summer 2027 Tour', 58.00, 3, 3); -- Rick Astley, Groupama Stadium, Décines-Charpieu

COMMIT;

-- Verify (should list the 5 new events):
-- SELECT event_id, event_date, tour_name, artist_id, venue_id FROM event WHERE event_date > NOW();

-- Rollback (only if needed, and only before anyone wishlists them):
-- DELETE FROM event WHERE event_date >= '2027-01-01' AND tour_name IN ('2027 World Tour', 'Summer 2027 Tour');

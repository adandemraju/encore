-- ADVANCED SQL

-- In the app, every value written below as a literal (user 1, event 94, 'Coldplay', ...)
-- is a %s parameter filled in by mysql-connector-python, never pasted into the SQL text.
-- That is what prevents SQL injection. The example values are only so each query can be
-- run on its own in SQLTools.

USE encore;

-- 1. CHECK constraints

-- created checkRank: a concert's rank in a user's list must be 1 or higher.
-- (Like all CHECKs, it allows NULL, because rank_position allows NULL.)
ALTER TABLE attended
  ADD CONSTRAINT checkRank CHECK (rank_position >= 1);

-- created checkTicketPrice: a ticket price can't be negative.
ALTER TABLE event
  ADD CONSTRAINT checkTicketPrice CHECK (ticket_price_usd >= 0);

-- check: this is rejected with error 3819 (check constraint violated)
-- UPDATE attended SET rank_position = 0 WHERE user_id = 1 AND event_id = 94;


-- 2. Stored procedure


-- created updateConcertRanking: sets one attended concert's rank.
-- The body is a single statement, so no DELIMITER is needed.
-- The app calls it inside a transaction that first shifts the other concerts (section 7).
CREATE PROCEDURE updateConcertRanking(
    IN userID INT,
    IN eventID INT,
    IN newRank INT
)
UPDATE attended
SET rank_position = newRank
WHERE user_id = userID
  AND event_id = eventID;

-- created permission for the app account to run ONLY this procedure (least privilege)
GRANT EXECUTE ON PROCEDURE encore.updateConcertRanking TO 'encore_app'@'%';

-- used by: My Concerts > Move (routes/attendance.py _move_rank)
-- CALL updateConcertRanking(1, 94, 2);


-- 3. Multi-table joins, search, filter and sort

-- used by: Concerts page (routes/concerts.py concert_list). The app only adds the WHERE
-- conditions the user filled in. LIKE wildcards in the search text are escaped
-- (so "50%" matches literally), and ORDER BY comes from a fixed allowlist of 4 options
-- because column names can't be %s parameters.
SELECT event.event_id, event.event_date, event.tour_name, event.ticket_price_usd,
       artist.name AS artist_name, venue.name AS venue_name, venue.city
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue  ON event.venue_id  = venue.venue_id
JOIN artist_genre ON artist.artist_id = artist_genre.artist_id   -- only when filtering by genre
WHERE artist_genre.genre = 'pop'
  AND artist.name LIKE '%Taylor%'
  AND venue.city = 'Atlanta'
  AND event.ticket_price_usd <= 250
ORDER BY event.event_date DESC, event.event_id;

-- used by: concert page (routes/concerts.py concert_detail). An artist is in exactly one
-- of band / solo_artist (rule 7), so LEFT JOIN both: one side is always NULL.
SELECT event.event_id, event.event_date, event.tour_name, event.ticket_price_usd,
       artist.artist_id, artist.name AS artist_name,
       band.formed_year, solo_artist.birth_year,
       venue.name AS venue_name, venue.street_address, venue.city,
       venue.state, venue.zip_code, venue.capacity,
       event.created_by, creator.username AS creator_username
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue  ON event.venue_id  = venue.venue_id
LEFT JOIN user creator ON event.created_by = creator.user_id   -- NULL = catalogue concert
LEFT JOIN band        ON artist.artist_id = band.artist_id
LEFT JOIN solo_artist ON artist.artist_id = solo_artist.artist_id
WHERE event.event_id = 94;

-- used by: concert page setlist, ordered by position
SELECT position, song_title, is_encore
FROM setlist_song
WHERE event_id = 94
ORDER BY position;


-- 4. Aggregation: GROUP BY and HAVING


-- used by: Trending > Most attended. LEFT JOIN keeps concerts with no attendees (count 0);
-- COUNT(attended.user_id) counts only matching rows, not NULLs.
SELECT event.event_id, event.event_date, artist.name AS artist_name,
       venue.name AS venue_name, venue.city,
       COUNT(attended.user_id) AS attendance_count
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue  ON event.venue_id  = venue.venue_id
LEFT JOIN attended ON event.event_id = attended.event_id
GROUP BY event.event_id, event.event_date, artist.name, venue.name, venue.city
ORDER BY attendance_count DESC, event.event_date DESC
LIMIT 10;

-- used by: Trending > Most wishlisted
SELECT event.event_id, event.event_date, artist.name AS artist_name,
       venue.name AS venue_name, venue.city,
       COUNT(wishlist.user_id) AS wishlist_count
FROM event
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue  ON event.venue_id  = venue.venue_id
LEFT JOIN wishlist ON event.event_id = wishlist.event_id
GROUP BY event.event_id, event.event_date, artist.name, venue.name, venue.city
ORDER BY wishlist_count DESC, event.event_date ASC
LIMIT 10;

-- used by: Trending > Big crowds. The Milestone 2 HAVING query is kept unchanged as the
-- derived table `popular`; the outer joins only add names for display.
SELECT event.event_id, event.event_date, artist.name AS artist_name,
       venue.name AS venue_name, venue.city, popular.attendance_count
FROM (
    SELECT event_id, COUNT(user_id) AS attendance_count
    FROM attended
    GROUP BY event_id
    HAVING COUNT(user_id) > 10
) AS popular
JOIN event  ON popular.event_id = event.event_id
JOIN artist ON event.artist_id  = artist.artist_id
JOIN venue  ON event.venue_id   = venue.venue_id
ORDER BY popular.attendance_count DESC, event.event_date DESC;


-- 5. Subqueries


-- used by: Trending > Above-average attendance. Nested subquery: the innermost query counts
-- fans per concert, AVG averages those counts, and HAVING keeps concerts above it.
SELECT event.event_id, event.event_date, artist.name AS artist_name,
       venue.name AS venue_name, venue.city, counts.attendance_count
FROM (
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
    )
) AS counts
JOIN event  ON counts.event_id = event.event_id
JOIN artist ON event.artist_id = artist.artist_id
JOIN venue  ON event.venue_id  = venue.venue_id
ORDER BY counts.attendance_count DESC, event.event_date DESC;

-- used by: profile page > "Fans who were also there". IN subquery: everyone who attended
-- any concert this user attended, excluding the user. DISTINCT turns "one row per shared
-- concert" into "one row per fan". email and password_hash are never selected.
SELECT DISTINCT user.user_id, user.username, user.display_name, user.home_city, user.home_state
FROM user
JOIN attended ON user.user_id = attended.user_id
WHERE attended.event_id IN (
    SELECT event_id
    FROM attended
    WHERE user_id = 1
)
AND user.user_id <> 1
ORDER BY user.username
LIMIT 12;

-- used by: profile stats bar. Three scalar subqueries in one round trip; the counts are
-- computed, never stored (rule 11).
SELECT (SELECT COUNT(*) FROM follows  WHERE follower_id = 1) AS following,
       (SELECT COUNT(*) FROM follows  WHERE followee_id = 1) AS followers,
       (SELECT COUNT(*) FROM wishlist WHERE user_id     = 1) AS wishlisted;

-- used by: concert page popularity ("Encore users went / want to go")
SELECT (SELECT COUNT(*) FROM attended WHERE event_id = 94) AS attendees,
       (SELECT COUNT(*) FROM wishlist WHERE event_id = 94) AS wishlisted;


-- 6. UNION ALL: the home activity feed

-- used by: Home > Following (routes/main.py get_feed). attended and wishlist have different
-- columns, so each side of the UNION ALL selects the same shape (NULL where a column doesn't
-- apply). The shared names are joined in once, outside. The IN subquery keeps only people
-- the viewer follows (the Everyone tab leaves out that WHERE clause).
SELECT activity.kind, activity.happened_at, activity.rank_position, activity.notes,
       user.user_id, user.username, user.display_name,
       event.event_id, event.event_date, event.tour_name,
       artist.artist_id, artist.name AS artist_name,
       venue.name AS venue_name, venue.city
FROM (
    SELECT 'attended' AS kind, user_id, event_id,
           created_at AS happened_at, rank_position, notes
    FROM attended
    UNION ALL
    SELECT 'wishlist' AS kind, user_id, event_id,
           added_at AS happened_at, NULL AS rank_position, NULL AS notes
    FROM wishlist
) AS activity
JOIN user   ON activity.user_id  = user.user_id
JOIN event  ON activity.event_id = event.event_id
JOIN artist ON event.artist_id   = artist.artist_id
JOIN venue  ON event.venue_id    = venue.venue_id
WHERE activity.user_id IN (SELECT followee_id FROM follows WHERE follower_id = 1)
ORDER BY activity.happened_at DESC, activity.user_id, activity.event_id
LIMIT 30;


-- 7. Business rules enforced inside single statements


-- used by: Wishlist > Add (routes/wishlist.py). INSERT ... SELECT inserts a row only if the
-- concert exists AND is upcoming (rule 4). 0 rows affected = refused; a duplicate is
-- rejected by the (user_id, event_id) primary key (error 1062).
INSERT INTO wishlist (user_id, event_id)
SELECT 1, event_id FROM event WHERE event_id = 9 AND event_date > NOW();

-- used by: Follow button (routes/social.py). Inserts only if the target user exists and
-- is not yourself (rule 5: no self-following).
INSERT INTO follows (follower_id, followee_id)
SELECT 1, user_id FROM user WHERE user_id = 5 AND user_id <> 1;

-- used by: Register (routes/auth.py). The password is hashed in Python (scrypt) before it
-- reaches SQL. If two people register the same name at once, uq_user_username rejects
-- the second (error 1062).
INSERT INTO user (username, email, password_hash, display_name, home_city, home_state)
VALUES ('newfan', 'newfan@example.com', '<scrypt hash>', 'New Fan', 'Charlottesville', 'VA');

-- used by: Log in. One query, by username OR email; the password check happens in Python.
SELECT user_id, password_hash FROM user WHERE username = 'newfan' OR email = 'newfan';

-- used by: Unfollow, Remove from wishlist. The owner is always in the WHERE clause, so a
-- user can only delete their own rows (0 rows affected = not found / not yours).
DELETE FROM follows  WHERE follower_id = 1 AND followee_id = 5;
DELETE FROM wishlist WHERE user_id = 1 AND event_id = 9;


-- 8. Transactions with row locking (several statements, all or nothing)


-- used by: "I was there" (routes/attendance.py log). Logging a concert at a chosen rank.
START TRANSACTION;
  -- lock this user's attended rows so two simultaneous logs can't both take rank N+1
  SELECT COALESCE(MAX(rank_position), 0) + 1 AS next_rank
  FROM attended WHERE user_id = 1 FOR UPDATE;
  -- insert at the bottom (rank N+1), only if the concert is in the past (rule 4)
  INSERT INTO attended (user_id, event_id, rank_position, notes, attended_with, seat_section)
  SELECT 1, event_id, 8, 'Amazing show', 'Friends', 'Floor'
  FROM event WHERE event_id = 95 AND event_date <= NOW();
  -- then move it up to the chosen rank, e.g. #2: the concerts from #2 down slide down one...
  UPDATE attended SET rank_position = rank_position + 1
  WHERE user_id = 1 AND rank_position >= 2 AND rank_position < 8;
  -- ...and the stored procedure sets the new concert's rank
  CALL updateConcertRanking(1, 95, 2);
COMMIT;

-- used by: My Concerts > Remove. Deletes only the attendance (never the shared concert,
-- rule 6) and closes the gap so ranks stay 1..N (rule 3).
START TRANSACTION;
  SELECT rank_position FROM attended WHERE user_id = 1 AND event_id = 95 FOR UPDATE;
  DELETE FROM attended WHERE user_id = 1 AND event_id = 95;
  UPDATE attended SET rank_position = rank_position - 1
  WHERE user_id = 1 AND rank_position > 2;
COMMIT;

-- used by: Add a concert (routes/add_concert.py new). A new artist, its subtype, genres,
-- venue, concert and setlist go in one transaction, so a failure leaves no half-created
-- artist or venue. Each new ID comes from LAST_INSERT_ID() (cursor.lastrowid in Python).
START TRANSACTION;
  INSERT INTO artist (name, mbid) VALUES ('The Example Band', NULL);   -- rule 8: MBID optional
  SET @artist = LAST_INSERT_ID();
  INSERT INTO band (artist_id, formed_year) VALUES (@artist, 2019);    -- rule 7: band OR solo
  INSERT INTO artist_genre (artist_id, genre) VALUES (@artist, 'indie rock');
  INSERT INTO venue (name, phone, capacity, street_address, city, state, zip_code)
  VALUES ('Example Hall', '4345550100', 750, '1 Main St', 'Charlottesville', 'VA', '22902');  -- rule 9
  SET @venue = LAST_INSERT_ID();
  -- the SELECT yields a row only if both the artist and venue exist
  INSERT INTO event (event_date, tour_name, ticket_price_usd, artist_id, venue_id, created_by)
  SELECT '2025-04-12', 'Spring Tour', 35.50, artist.artist_id, venue.venue_id, 1
  FROM artist JOIN venue ON venue.venue_id = @venue WHERE artist.artist_id = @artist;
  SET @event = LAST_INSERT_ID();
  INSERT INTO setlist_song (event_id, position, song_title, is_encore) VALUES
    (@event, 1, 'Opener', 0), (@event, 2, 'Second Song', 0), (@event, 3, 'Closing Song', 1);  -- rule 10
ROLLBACK;   -- (example only; the app COMMITs)

-- used by: Delete a concert you added (routes/add_concert.py delete). Only the creator, and
-- only while no OTHER user has logged or wishlisted it. Locking the event row makes other
-- users' new attended/wishlist rows for it wait until this transaction ends.
START TRANSACTION;
  SELECT event_id FROM event WHERE event_id = 178 AND created_by = 1 FOR UPDATE;
  SELECT (SELECT COUNT(*) FROM attended WHERE event_id = 178 AND user_id <> 1)
       + (SELECT COUNT(*) FROM wishlist WHERE event_id = 178 AND user_id <> 1) AS other_fans;
  -- if other_fans = 0: remove the creator's own rows, then the concert
  DELETE FROM wishlist     WHERE user_id = 1 AND event_id = 178;
  DELETE FROM attended     WHERE user_id = 1 AND event_id = 178;
  DELETE FROM setlist_song WHERE event_id = 178;
  DELETE FROM event        WHERE event_id = 178 AND created_by = 1;
  -- safety net: the foreign keys are NO ACTION, so if anyone else still references the
  -- concert, this DELETE fails (error 1451 or 1217) and everything rolls back.
COMMIT;


-- 9. Window function: renumbering ranks


-- used by: data maintenance (02_load_data.sql steps 6 and 7). After rows are deleted,
-- ROW_NUMBER() renumbers every user's ranks to 1..N in their existing order. The window
-- function runs in a derived table, which MySQL builds first, so `attended` can be read
-- and updated in the same statement.
UPDATE attended
JOIN (
    SELECT user_id, event_id,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY rank_position, event_id) AS new_rank
    FROM attended
) AS renumbered
  ON attended.user_id = renumbered.user_id AND attended.event_id = renumbered.event_id
SET attended.rank_position = renumbered.new_rank
WHERE attended.rank_position <> renumbered.new_rank;

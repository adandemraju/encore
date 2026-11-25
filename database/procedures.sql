-- Encore: Milestone 2 sections 9 (CHECK constraints) and 10 (stored procedure).
-- Run ONCE as root in SQLTools. encore_app has no ALTER/CREATE ROUTINE/GRANT
-- privileges by design.
-- Pre-checked 2026-11-24: no rank_position < 1, no ticket_price_usd < 0, no NULLs.
--
-- NOTE: no DELIMITER lines. DELIMITER is a command of the mysql CLI, not SQL, and
-- SQLTools does not support it. The procedure body is a single statement, so it
-- can be created without changing the delimiter.

-- 1) CHECK constraints (Milestone 2 section 9). Like the milestone notes, these
--    allow NULL because the columns are nullable; they do NOT enforce NOT NULL.
ALTER TABLE attended
  ADD CONSTRAINT checkRank CHECK (rank_position >= 1);

ALTER TABLE event
  ADD CONSTRAINT checkTicketPrice CHECK (ticket_price_usd >= 0);

-- 2) Stored procedure (Milestone 2 section 10), same body as the milestone.
--    It updates only the one attendance row; the app shifts the other ranks
--    around it inside the same transaction (routes/attendance.py _move_rank).
CREATE PROCEDURE updateConcertRanking(
    IN userID INT,
    IN eventID INT,
    IN newRank INT
)
UPDATE attended
SET rank_position = newRank
WHERE user_id = userID
  AND event_id = eventID;

-- 3) Least privilege: the app account may run THIS procedure only.
GRANT EXECUTE ON PROCEDURE encore.updateConcertRanking TO 'encore_app'@'%';

-- Verify:
-- SELECT CONSTRAINT_NAME, CHECK_CLAUSE FROM information_schema.CHECK_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = 'encore';
-- SHOW PROCEDURE STATUS WHERE Db = 'encore';
-- SHOW GRANTS FOR 'encore_app'@'%';

-- Rollback (only if needed):
-- REVOKE EXECUTE ON PROCEDURE encore.updateConcertRanking FROM 'encore_app'@'%';
-- DROP PROCEDURE updateConcertRanking;
-- ALTER TABLE event DROP CHECK checkTicketPrice;
-- ALTER TABLE attended DROP CHECK checkRank;

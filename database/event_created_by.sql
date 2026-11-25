-- Encore: ownership for user-added concerts (approved by user 2026-11-24).
-- Run as ROOT in SQLTools (encore_app has no ALTER privilege). Run the whole file.
--
-- created_by = the user who added the concert through the app.
-- NULL       = catalogue concert (Milestone 2 / setlist.fm import / synthetic): read-only in the app.
-- ON DELETE SET NULL: if a user account were ever deleted, their concerts stay in the shared
-- catalogue (rule 6) and simply become unowned.
-- No GRANT change needed: encore_app already has SELECT/INSERT/UPDATE/DELETE on encore.*.

ALTER TABLE event
  ADD COLUMN created_by INT NULL,
  ADD CONSTRAINT fk_event_created_by
      FOREIGN KEY (created_by) REFERENCES user (user_id) ON DELETE SET NULL;

-- Concert #178 (Olivia Rodrigo, Barclays Center, 2027-02-11) was added through the app
-- before this column existed; assign it to the account that added it (ananya_test).
UPDATE event
SET created_by = (SELECT user_id FROM user WHERE username = 'ananya_test')
WHERE event_id = 178 AND created_by IS NULL;

-- Verify:
SHOW CREATE TABLE event;
SELECT event_id, created_by FROM event WHERE created_by IS NOT NULL;

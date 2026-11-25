-- Encore: FINAL schema, exported read-only from the live Cloud SQL database (MySQL 8).
-- Exported 2026-11-24 with SHOW CREATE TABLE as encore_app. AUTO_INCREMENT counters removed.
-- Tables are listed in foreign-key order, so this file can rebuild an EMPTY database.
-- It reflects all changes applied after Milestone 2: database/schema/constraints.sql,
-- procedures.sql (CHECK constraints + updateConcertRanking) and event_created_by.sql.
-- Do NOT run it against the live database (the tables already exist).

-- user
CREATE TABLE `user` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(255) DEFAULT NULL,
  `email` varchar(255) DEFAULT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  `display_name` varchar(255) DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `home_city` varchar(255) DEFAULT NULL,
  `home_state` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uq_user_username` (`username`),
  UNIQUE KEY `uq_user_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- artist
CREATE TABLE `artist` (
  `artist_id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) DEFAULT NULL,
  `mbid` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`artist_id`),
  UNIQUE KEY `uq_artist_mbid` (`mbid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- band
CREATE TABLE `band` (
  `artist_id` int NOT NULL,
  `formed_year` int DEFAULT NULL,
  PRIMARY KEY (`artist_id`),
  CONSTRAINT `band_ibfk_1` FOREIGN KEY (`artist_id`) REFERENCES `artist` (`artist_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- solo_artist
CREATE TABLE `solo_artist` (
  `artist_id` int NOT NULL,
  `birth_year` int DEFAULT NULL,
  PRIMARY KEY (`artist_id`),
  CONSTRAINT `solo_artist_ibfk_1` FOREIGN KEY (`artist_id`) REFERENCES `artist` (`artist_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- artist_genre
CREATE TABLE `artist_genre` (
  `artist_id` int NOT NULL,
  `genre` varchar(255) NOT NULL,
  PRIMARY KEY (`artist_id`,`genre`),
  CONSTRAINT `artist_genre_ibfk_1` FOREIGN KEY (`artist_id`) REFERENCES `artist` (`artist_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- venue
CREATE TABLE `venue` (
  `venue_id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) DEFAULT NULL,
  `phone` varchar(20) DEFAULT NULL,
  `capacity` int DEFAULT NULL,
  `street_address` varchar(255) DEFAULT NULL,
  `city` varchar(255) DEFAULT NULL,
  `state` varchar(255) DEFAULT NULL,
  `zip_code` varchar(10) DEFAULT NULL,
  PRIMARY KEY (`venue_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- event
CREATE TABLE `event` (
  `event_id` int NOT NULL AUTO_INCREMENT,
  `event_date` datetime DEFAULT NULL,
  `tour_name` varchar(255) DEFAULT NULL,
  `ticket_price_usd` decimal(10,2) DEFAULT NULL,
  `artist_id` int DEFAULT NULL,
  `venue_id` int DEFAULT NULL,
  `created_by` int DEFAULT NULL,
  PRIMARY KEY (`event_id`),
  UNIQUE KEY `uq_event_artist_venue_date` (`artist_id`,`venue_id`,`event_date`),
  KEY `venue_id` (`venue_id`),
  KEY `fk_event_created_by` (`created_by`),
  CONSTRAINT `event_ibfk_1` FOREIGN KEY (`artist_id`) REFERENCES `artist` (`artist_id`),
  CONSTRAINT `event_ibfk_2` FOREIGN KEY (`venue_id`) REFERENCES `venue` (`venue_id`),
  CONSTRAINT `fk_event_created_by` FOREIGN KEY (`created_by`) REFERENCES `user` (`user_id`) ON DELETE SET NULL,
  CONSTRAINT `checkTicketPrice` CHECK ((`ticket_price_usd` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- setlist_song
CREATE TABLE `setlist_song` (
  `event_id` int NOT NULL,
  `position` int NOT NULL,
  `song_title` varchar(255) DEFAULT NULL,
  `is_encore` tinyint(1) DEFAULT NULL,
  PRIMARY KEY (`event_id`,`position`),
  CONSTRAINT `setlist_song_ibfk_1` FOREIGN KEY (`event_id`) REFERENCES `event` (`event_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- attended
CREATE TABLE `attended` (
  `user_id` int NOT NULL,
  `event_id` int NOT NULL,
  `rank_position` int DEFAULT NULL,
  `notes` varchar(255) DEFAULT NULL,
  `attended_with` varchar(255) DEFAULT NULL,
  `seat_section` varchar(255) DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`,`event_id`),
  KEY `event_id` (`event_id`),
  CONSTRAINT `attended_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`),
  CONSTRAINT `attended_ibfk_2` FOREIGN KEY (`event_id`) REFERENCES `event` (`event_id`),
  CONSTRAINT `checkRank` CHECK ((`rank_position` >= 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- wishlist
CREATE TABLE `wishlist` (
  `user_id` int NOT NULL,
  `event_id` int NOT NULL,
  `added_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`,`event_id`),
  KEY `event_id` (`event_id`),
  CONSTRAINT `wishlist_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`),
  CONSTRAINT `wishlist_ibfk_2` FOREIGN KEY (`event_id`) REFERENCES `event` (`event_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- follows
CREATE TABLE `follows` (
  `follower_id` int NOT NULL,
  `followee_id` int NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`follower_id`,`followee_id`),
  KEY `followee_id` (`followee_id`),
  CONSTRAINT `follows_ibfk_1` FOREIGN KEY (`follower_id`) REFERENCES `user` (`user_id`),
  CONSTRAINT `follows_ibfk_2` FOREIGN KEY (`followee_id`) REFERENCES `user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

-- Stored procedure, as created by database/schema/procedures.sql (encore_app has EXECUTE
-- on it but cannot read its body). Single statement, so no DELIMITER is needed.
CREATE PROCEDURE updateConcertRanking(
    IN userID INT,
    IN eventID INT,
    IN newRank INT
)
UPDATE attended
SET rank_position = newRank
WHERE user_id = userID
  AND event_id = eventID;

GRANT EXECUTE ON PROCEDURE encore.updateConcertRanking TO 'encore_app'@'%';

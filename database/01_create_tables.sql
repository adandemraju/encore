
CREATE DATABASE IF NOT EXISTS encore;
USE encore;

-- 1. Tables


-- created user table
CREATE TABLE user (
    user_id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(255),
    email VARCHAR(255),
    password_hash VARCHAR(255),
    display_name VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    home_city VARCHAR(255),
    home_state VARCHAR(255),
    PRIMARY KEY(user_id)
);

-- created venue table
CREATE TABLE venue (
    venue_id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(255),
    phone VARCHAR(20),
    capacity INT,
    street_address VARCHAR(255),
    city VARCHAR(255),
    state VARCHAR(255),
    zip_code VARCHAR(10),
    PRIMARY KEY(venue_id)
);

-- created artist table
CREATE TABLE artist (
    artist_id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(255),
    mbid VARCHAR(255),
    PRIMARY KEY(artist_id)
);

-- created band table
CREATE TABLE band (
    artist_id INT NOT NULL,
    formed_year INT,
    PRIMARY KEY(artist_id),
    FOREIGN KEY(artist_id) REFERENCES artist(artist_id)
);

-- created solo_artist table
CREATE TABLE solo_artist (
    artist_id INT NOT NULL,
    birth_year INT,
    PRIMARY KEY(artist_id),
    FOREIGN KEY(artist_id) REFERENCES artist(artist_id)
);

-- created artist_genre table
CREATE TABLE artist_genre (
    artist_id INT NOT NULL,
    genre VARCHAR(255) NOT NULL,
    PRIMARY KEY(artist_id, genre),
    FOREIGN KEY(artist_id) REFERENCES artist(artist_id)
);

-- created event table
CREATE TABLE event (
    event_id INT NOT NULL AUTO_INCREMENT,
    event_date DATETIME,
    tour_name VARCHAR(255),
    ticket_price_usd DECIMAL(10,2),
    artist_id INT,
    venue_id INT,
    PRIMARY KEY(event_id),
    FOREIGN KEY(artist_id) REFERENCES artist(artist_id),
    FOREIGN KEY(venue_id) REFERENCES venue(venue_id)
);

-- created setlist_song table
CREATE TABLE setlist_song (
    event_id INT NOT NULL,
    position INT NOT NULL,
    song_title VARCHAR(255),
    is_encore BOOLEAN,
    PRIMARY KEY(event_id, position),
    FOREIGN KEY(event_id) REFERENCES event(event_id)
);

-- created attended table
CREATE TABLE attended (
    user_id INT NOT NULL,
    event_id INT NOT NULL,
    rank_position INT,
    notes VARCHAR(255),
    attended_with VARCHAR(255),
    seat_section VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, event_id),
    FOREIGN KEY(user_id) REFERENCES user(user_id),
    FOREIGN KEY(event_id) REFERENCES event(event_id)
);

-- created wishlist table
CREATE TABLE wishlist (
    user_id INT NOT NULL,
    event_id INT NOT NULL,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, event_id),
    FOREIGN KEY(user_id) REFERENCES user(user_id),
    FOREIGN KEY(event_id) REFERENCES event(event_id)
);

-- created follows table
CREATE TABLE follows (
    follower_id INT NOT NULL,
    followee_id INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(follower_id, followee_id),
    FOREIGN KEY(follower_id) REFERENCES user(user_id),
    FOREIGN KEY(followee_id) REFERENCES user(user_id)
);


-- 2. Constraints and columns added after Milestone 2


-- created UNIQUE constraints for the candidate keys from Milestone 1:
-- usernames and emails are unique, an MBID identifies one artist (NULL allowed for
-- user-added artists), and one artist plays one venue once per date (rule 1).
-- Not added: UNIQUE (user_id, rank_position), because re-ranking shifts several rows one at a time.
ALTER TABLE user
  ADD CONSTRAINT uq_user_username UNIQUE (username),
  ADD CONSTRAINT uq_user_email    UNIQUE (email);

ALTER TABLE artist
  ADD CONSTRAINT uq_artist_mbid UNIQUE (mbid);

ALTER TABLE event
  ADD CONSTRAINT uq_event_artist_venue_date UNIQUE (artist_id, venue_id, event_date);

-- created event.created_by: who added a concert through the app (NULL = catalogue
-- concert, read-only in the app). Lets only the creator edit/delete it.
-- ON DELETE SET NULL: deleting an account never deletes shared concerts (rule 6).
ALTER TABLE event
  ADD COLUMN created_by INT NULL,
  ADD CONSTRAINT fk_event_created_by
      FOREIGN KEY (created_by) REFERENCES user (user_id) ON DELETE SET NULL;


-- 3. Database-level security: the application account


-- created encore_app, the only account the web app uses. It can read and change rows
-- but cannot create, alter or drop anything. The password is set privately and kept
-- in each developer's .env file (never committed).
CREATE USER 'encore_app'@'%' IDENTIFIED BY '<set privately>';
GRANT SELECT, INSERT, UPDATE, DELETE ON encore.* TO 'encore_app'@'%';
-- (03_advanced_sql.sql also grants EXECUTE on the ranking procedure.)

-- check: SHOW GRANTS FOR 'encore_app'@'%';

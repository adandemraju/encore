-- Encore: APPROXIMATE average ticket prices for the 80 events imported from setlist.fm.
-- One price per tour, applied to every imported show of that tour. These are
-- published or derived box-office AVERAGES (not the price of any specific seat),
-- researched 2026-11-24. Document as approximate in the report.
--   "derived" = reported gross / reported tickets, computed by us.
-- Only fills rows where ticket_price_usd IS NULL, so it never overwrites
-- Milestone 2 prices or the synthetic 2027 events. Safe to re-run.
-- Run as root or encore_app (UPDATE privilege).

START TRANSACTION;

-- Taylor Swift, The Eras Tour: $238.95, Pollstar 2023 year-end average
-- https://news.pollstar.com/?p=1191503
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 238.95 WHERE artist.name = 'Taylor Swift' AND event.ticket_price_usd IS NULL;

-- Beyoncé, Renaissance World Tour: $207 (derived: Billboard $579.8M / 2.8M tickets)
-- https://hypebeast.com/2023/9/beyonce-renaissance-world-tour-highest-grossing-tour-female-artist
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 207.00 WHERE artist.name = 'Beyoncé' AND event.ticket_price_usd IS NULL;

-- Harry Styles, Love On Tour: $115.07, Pollstar mid-year 2023
-- https://news.pollstar.com/2023/06/26/mid-year-top-tours-no-3-harry-styles-love-on-tour
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 115.07 WHERE artist.name = 'Harry Styles' AND event.ticket_price_usd IS NULL;

-- The Weeknd, After Hours Til Dawn: $152.72, Pollstar 2025 leg
-- https://news.pollstar.com/2025/12/15/a-starboy-on-the-road-the-weeknds-after-hours-til-dawn-trek-claims-no-6-on-top-tours-chart
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 152.72 WHERE artist.name = 'The Weeknd' AND event.ticket_price_usd IS NULL;

-- Coldplay, Music of the Spheres: $115.69 (derived: Pollstar $1.52B / 13,138,644 tickets)
-- https://news.pollstar.com/2025/12/12/music-of-the-spheres-final-year-puts-record-setting-coldplay-at-no-3-on-worldwide-tours-chart/
-- (Only the 5 imported Coldplay shows have NULL prices; Milestone 2 / 2027 rows are untouched.)
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 115.69 WHERE artist.name = 'Coldplay' AND event.ticket_price_usd IS NULL;

-- Metallica, M72 World Tour: $119.64, Pollstar 2024 year-end
-- https://news.pollstar.com/2024/12/16/masters-of-rock-metallica-lands-at-no-9/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 119.64 WHERE artist.name = 'Metallica' AND event.ticket_price_usd IS NULL;

-- Foo Fighters, Everything or Nothing at All: NO reliable source found -> left NULL ("Not listed").

-- Arctic Monkeys, The Car: $122.62, resale-ticket blog estimate (LOW confidence)
-- https://www.barrystickets.com/blog/arctic-monkeys-the-car-tour-2023-tickets-dates-venues-cities/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 122.62 WHERE artist.name = 'Arctic Monkeys' AND event.ticket_price_usd IS NULL;

-- Olivia Rodrigo, GUTS World Tour: $120.24 (derived: Pollstar $197.2M / 1.64M tickets)
-- https://news.pollstar.com/?p=1219095
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 120.24 WHERE artist.name = 'Olivia Rodrigo' AND event.ticket_price_usd IS NULL;

-- SZA, SOS Tour: $144.96 (derived: Billboard $34.5M / 238,000 tickets)
-- https://uproxx.com/music/sza-sos-north-american-tour-grossed-34-million
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 144.96 WHERE artist.name = 'SZA' AND event.ticket_price_usd IS NULL;

-- Billie Eilish, HIT ME HARD AND SOFT: $179, Akra analysis via Hypebot (non-North-American shows; MEDIUM confidence)
-- https://www.hypebot.com/most-expensive-concert-of-2025/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 179.00 WHERE artist.name = 'Billie Eilish' AND event.ticket_price_usd IS NULL;

-- Sabrina Carpenter, Short n' Sweet: $116.76 (derived: Pollstar $1.61M avg gross / 13,789 avg tickets; LOW-MEDIUM confidence)
-- https://news.pollstar.com/2025/04/04/this-weeks-top-tours-sabrina-carpenter-impacts-charts-with-european-boxoffice-success/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 116.76 WHERE artist.name = 'Sabrina Carpenter' AND event.ticket_price_usd IS NULL;

-- Bad Bunny, World's Hottest Tour: $176.64, Digital Music News (2,478,796 tickets)
-- https://www.digitalmusicnews.com/2022/12/13/bad-bunny-rakes-in-435-million-in-2022-touring/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 176.64 WHERE artist.name = 'Bad Bunny' AND event.ticket_price_usd IS NULL;

-- Drake, It's All A Blur: $184.78, Touring Data via Pollstar coverage (33 of 56 shows reported)
-- https://news.pollstar.com/2023/08/04/chart-scene-drakes-its-all-a-blur-tour-earns-chart-debut/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 184.78 WHERE artist.name = 'Drake' AND event.ticket_price_usd IS NULL;

-- Travis Scott, Circus Maximus: $121.21 (derived: Pollstar $200M / 1.65M tickets)
-- https://news.pollstar.com/2025/11/25/travis-scott-wraps-circus-maximus-world-tour/
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 121.21 WHERE artist.name = 'Travis Scott' AND event.ticket_price_usd IS NULL;

-- Kendrick Lamar, The Big Steppers: $119.35, Touring Data ($110.9M / 929,056 tickets)
-- https://americansongwriter.com/kendrick-lamars-big-steppers-tour-becomes-highest-grossing-rap-tour-ever
UPDATE event JOIN artist ON event.artist_id = artist.artist_id
SET event.ticket_price_usd = 119.35 WHERE artist.name = 'Kendrick Lamar' AND event.ticket_price_usd IS NULL;

COMMIT;

-- Verify: should be 5 rows (Foo Fighters) still NULL.
-- SELECT artist.name, COUNT(*) FROM event JOIN artist USING (artist_id) WHERE ticket_price_usd IS NULL GROUP BY artist.name;

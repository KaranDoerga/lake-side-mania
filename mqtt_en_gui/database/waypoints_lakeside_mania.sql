-- =============================================================
-- Lake Side Mania — Volledige database setup
-- Maakt alles aan van scratch
-- =============================================================

CREATE DATABASE IF NOT EXISTS lsm_trein_sw;
USE lsm_trein_sw;
SET SQL_SAFE_UPDATES = 0;

-- ---------------------------------------------------------
-- STAP 1: Tabellen aanmaken
-- ---------------------------------------------------------

CREATE TABLE IF NOT EXISTS attractie (
  id INT AUTO_INCREMENT PRIMARY KEY,
  naam VARCHAR(150) NOT NULL,
  x INT DEFAULT 0,
  y INT DEFAULT 0,
  wachttijd_minuten INT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS trein (
  id INT AUTO_INCREMENT PRIMARY KEY,
  naam VARCHAR(100) NOT NULL,
  capaciteit_totaal INT DEFAULT 0,
  huidige_attractie_id INT,
  status VARCHAR(255) NOT NULL DEFAULT 'wachtende',
  CONSTRAINT fk_trein_attractie FOREIGN KEY (huidige_attractie_id) REFERENCES attractie(id)
);

CREATE TABLE IF NOT EXISTS reisplan (
  id INT AUTO_INCREMENT PRIMARY KEY,
  ingecheckt_trein_id INT,
  CONSTRAINT fk_reisplan_trein FOREIGN KEY (ingecheckt_trein_id) REFERENCES trein(id)
);

CREATE TABLE IF NOT EXISTS reisplan_attractie (
  id INT AUTO_INCREMENT PRIMARY KEY,
  reisplan_id INT NOT NULL,
  attractie_id INT NOT NULL,
  CONSTRAINT fk_ra_reisplan FOREIGN KEY (reisplan_id) REFERENCES reisplan(id),
  CONSTRAINT fk_ra_attractie FOREIGN KEY (attractie_id) REFERENCES attractie(id)
);

CREATE TABLE IF NOT EXISTS waypoint (
  van_attractie_id INT NOT NULL,
  naar_attractie_id INT NOT NULL,
  instructies VARCHAR(255) NOT NULL,
  PRIMARY KEY (van_attractie_id, naar_attractie_id),
  CONSTRAINT fk_van_locatie_waypoint FOREIGN KEY (van_attractie_id) REFERENCES attractie(id),
  CONSTRAINT fk_naar_locatie_waypoint FOREIGN KEY (naar_attractie_id) REFERENCES attractie(id)
);

-- ---------------------------------------------------------
-- STAP 2: View aanmaken
-- ---------------------------------------------------------

CREATE OR REPLACE VIEW view_attractie_populariteit AS
SELECT
    a.id                    AS attractie_id,
    a.naam                  AS attractie_naam,
    a.wachttijd_minuten,
    COUNT(DISTINCT rp.id)   AS aantal_ingecheckte_reisplannen
FROM attractie a
LEFT JOIN reisplan_attractie rpa
    ON rpa.attractie_id = a.id
LEFT JOIN reisplan rp
    ON rp.id = rpa.reisplan_id
   AND rp.ingecheckt_trein_id IS NOT NULL
GROUP BY
    a.id, a.naam, a.wachttijd_minuten
ORDER BY
    aantal_ingecheckte_reisplannen DESC,
    a.naam;

-- ---------------------------------------------------------
-- STAP 3: Attracties invoegen (plattegrond locaties)
-- ---------------------------------------------------------

INSERT INTO attractie (id, naam, x, y, wachttijd_minuten) VALUES
  (1, 'Trein depot',    0, 0, 0),
  (2, 'Reuzenrad',      0, 0, 15),
  (3, 'Arcadehal',      0, 0, 20),
  (4, 'Achtbaan',       0, 0, 30),
  (5, 'Wildwaterbaan',  0, 0, 25),
  (6, 'Vrijevaltoren',  0, 0, 10);

-- ---------------------------------------------------------
-- STAP 4: Trein (shuttlebus) invoegen
-- ---------------------------------------------------------

INSERT INTO trein (id, naam, capaciteit_totaal, huidige_attractie_id, status) VALUES
  (1, 'Shania', 20, 1, 'wachtende');

-- ---------------------------------------------------------
-- STAP 5: Waypoint instructies
-- ---------------------------------------------------------

INSERT INTO waypoint (van_attractie_id, naar_attractie_id, instructies) VALUES
-- Vanaf Trein depot
(1, 4, 'vooruit, vooruit, vooruit, links, links'),
(1, 2, 'vooruit, vooruit, links, vooruit'),
(1, 3, 'rechts, links, vooruit'),
(1, 5, 'rechts, vooruit, vooruit, links, links, vooruit'),
(1, 6, 'vooruit, vooruit, vooruit, vooruit, vooruit, rechts, rechts'),

-- Terug naar Trein depot
(4, 1, 'rechts, vooruit, vooruit, vooruit, vooruit'),
(2, 1, 'rechts, vooruit, vooruit'),
(3, 1, 'rechts, links'),
(5, 1, 'rechts, vooruit, vooruit, links'),
(6, 1, 'links, links, vooruit, vooruit, vooruit, vooruit, vooruit'),

-- ---------------------------------------------------------
-- VERIFICATIE
-- ---------------------------------------------------------

SELECT '--- ATTRACTIES ---' AS '';
SELECT * FROM attractie;

SELECT '--- WAYPOINTS ---' AS '';
SELECT 
  a1.naam AS van,
  a2.naam AS naar,
  w.instructies
FROM waypoint w
JOIN attractie a1 ON a1.id = w.van_attractie_id
JOIN attractie a2 ON a2.id = w.naar_attractie_id
ORDER BY w.van_attractie_id, w.naar_attractie_id;

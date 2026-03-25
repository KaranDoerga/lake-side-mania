import sqlite3
from pathlib import Path
import sqlite3
from pathlib import Path


class Database:

    def __init__(self, path: str = "db/database.db"):
        self.path = path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(self.path)
        self.con.execute("PRAGMA foreign_keys = ON;")
        self.repair_database()
        self.fill_if_empty()

    def connection(self) -> sqlite3.Connection:
        return self.con

    def close(self):
        try:
            self.con.close()
        except Exception:
            pass

    def repair_database(self):
        cursor = self.con.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS attractie (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          naam TEXT NOT NULL,
          x INTEGER NOT NULL,
          y INTEGER NOT NULL,
          wachttijd_minuten INTEGER NOT NULL DEFAULT 0
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS trein (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          naam TEXT NOT NULL,
          capaciteit_totaal INTEGER NOT NULL,
          huidige_attractie_id INTEGER,
          FOREIGN KEY (huidige_attractie_id) REFERENCES attractie(id)
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reisplan (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          naam TEXT NOT NULL UNIQUE,
          geldig_op DATE NOT NULL,
          ingecheckt_trein_id INTEGER,
          FOREIGN KEY (ingecheckt_trein_id) REFERENCES trein(id)
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reisplan_attractie (
          reisplan_id INTEGER NOT NULL,
          attractie_id INTEGER NOT NULL,
          PRIMARY KEY (reisplan_id, attractie_id),
          FOREIGN KEY (reisplan_id) REFERENCES reisplan(id) ON DELETE CASCADE,
          FOREIGN KEY (attractie_id) REFERENCES attractie(id)
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          reisplan_id INTEGER NOT NULL UNIQUE,
          cijfer INTEGER NOT NULL,
          opmerking TEXT,
          FOREIGN KEY (reisplan_id) REFERENCES reisplan(id) ON DELETE CASCADE
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reservering (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          reisplan_id INTEGER NOT NULL,
          "type" TEXT NOT NULL,
          aantal INTEGER NOT NULL,
          FOREIGN KEY (reisplan_id) REFERENCES reisplan(id) ON DELETE CASCADE
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS nieuws (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          titel TEXT NOT NULL,
          inhoud TEXT NOT NULL,
          gepubliceerd_op DATETIME NOT NULL
        );
        """)

        self.con.commit()

    def fill_if_empty(self):
        cur = self.con.cursor()
        cur.execute("PRAGMA foreign_keys = ON;")

        try:
            cur.execute("SELECT COUNT(*) FROM attractie")
        except Exception:
            self.repair_database()
            cur.execute("SELECT COUNT(*) FROM attractie")

        count = cur.fetchone()[0]
        if count > 0:
            return

        sql_script = """
        INSERT INTO attractie (naam, x, y, wachttijd_minuten) VALUES
        ('Hoofdstation', 10, 10, 0),
        ('Tidal Twister',          120, 200, 35),
        ('Thunder Shore Coaster',  300, 420, 45),
        ('Foggy Falls',            480, 360, 20),
        ('Sunset Wheel',           240, 260, 15),
        ('Lake Serpent',           160, 140, 25),
        ('Harbor Carousel',        200, 120,  5),
        ('Wave Runner',            520, 220, 30);

        INSERT INTO trein (naam, capaciteit_totaal, huidige_attractie_id) VALUES
        ('De Shuttle Exprezzz', 260, 1);

        INSERT INTO reisplan (naam, geldig_op, ingecheckt_trein_id) VALUES
        ('Emma Jansen',     '2025-11-11', 1),
        ('Lars de Vries',   '2025-11-11', 1),
        ('Noah Bakker',     '2025-11-11', 1),
        ('Sofie Willems',   '2025-11-11', NULL),
        ('Milan Vos',       '2025-11-12', 1),
        ('Lotte van Dijk',  '2025-11-12', 1),
        ('Daan Meijer',     '2025-11-12', 1),
        ('Sara Kuipers',    '2025-11-12', NULL),
        ('Julia Verhoeven', '2025-11-13', 1),
        ('Finn Smit',       '2025-11-13', NULL);

        INSERT INTO reisplan_attractie (reisplan_id, attractie_id) VALUES
        (1, 2), (1, 4), (1, 6),
        (2, 2), (2, 3), (2, 4),
        (3, 2), (3, 3), (3, 5),
        (5, 2), (5, 3), (5, 7),
        (6, 2), (6, 5), (6, 7),
        (7, 2), (7, 3), (7, 5),
        (9, 5), (9, 2),
        (4, 4), (4, 6),
        (8, 4), (8, 6),
        (10, 6), (10, 4);

        INSERT INTO feedback (reisplan_id, cijfer, opmerking) VALUES
        (1, 8,  'Geweldige ervaring, vooral Tidal Twister!'),
        (2, 7,  'Mooie attracties, maar wat lang wachten bij Thunder Shore.'),
        (3, 9,  'Tidal Twister is mijn favoriet.'),
        (5, 2,  'Verschrikkelijk. Vooral het weer. Bah.'),
        (6, 7,  'Prima wachttijden en vriendelijk personeel.'),
        (7, 8,  'Goede dag gehad, veel gedaan.'),
        (9, 9,  'Tidal Twister twee keer gedaan, top!');

        INSERT INTO reservering (reisplan_id, "type", aantal) VALUES
        (1, 'mindervaliden_zitplaats', 1),
        (2, 'extra_ruimte', 1),
        (3, 'mindervaliden_zitplaats', 1),
        (5, 'extra_ruimte', 1),
        (6, 'mindervaliden_zitplaats', 1);

        INSERT INTO nieuws (titel, inhoud, gepubliceerd_op) VALUES
        ('Lake Side Mania viert jubileum', 'Speciaal vuurwerk en extra avondopenstelling dit weekend.', '2025-10-20 10:00:00'),
        ('Winternachten aangekondigd',     'Vanaf 1 december sfeerverlichting en warme choco op elk plein.', '2025-10-28 09:00:00'),
        ('Onderhoud Tidal Twister',        'Korte onderhoudsstop op 15 november in de ochtenduren.', '2025-11-05 08:30:00');
        """

        cur.executescript(sql_script)
        self.con.commit()


def connectDatabase(path: str = "db/database.db") -> Database:
    """Return a Database instance (keeps similar name to previous API)."""
    return Database(path)


def disconnectDatabase(db_or_con):
    """Close either a Database instance or a raw sqlite3.Connection."""
    if isinstance(db_or_con, Database):
        db_or_con.close()
        return
    try:
        db_or_con.close()
    except Exception:
        pass
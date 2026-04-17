# =============================================================
# database.py — Database connectie en queries
# =============================================================
# Leest attracties en waypoint-instructies uit de MySQL database.
# =============================================================

import mysql.connector
from mysql.connector import Error
import software.config as config


class Database:
    """Beheert de connectie met de LSM database."""

    def __init__(self):
        self.connection = None

    def connect(self):
        """Maakt verbinding met de MySQL database."""
        try:
            self.connection = mysql.connector.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                database=config.DB_NAME
            )
            if self.connection.is_connected():
                print(f"[DB] Verbonden met database '{config.DB_NAME}'")
                return True
        except Error as e:
            print(f"[DB] Fout bij verbinden: {e}")
            return False

    def disconnect(self):
        """Sluit de databaseverbinding."""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("[DB] Verbinding gesloten")

    def get_attracties(self):
        """
        Haalt alle attracties op uit de database.
        Returns: lijst van dicts met 'id' en 'naam'
        """
        if not self.connection or not self.connection.is_connected():
            print("[DB] Geen verbinding — gebruik fallback data")
            return self._fallback_attracties()

        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SELECT id, naam FROM attractie ORDER BY naam")
            resultaat = cursor.fetchall()
            cursor.close()
            print(f"[DB] {len(resultaat)} attracties opgehaald")
            return resultaat
        except Error as e:
            print(f"[DB] Fout bij ophalen attracties: {e}")
            return self._fallback_attracties()

    def get_waypoint_instructies(self, van_attractie_id, naar_attractie_id):
        """
        Haalt de rij-instructies op voor een route tussen twee attracties.
        
        Args:
            van_attractie_id: ID van de vertreklocatie
            naar_attractie_id: ID van de bestemming
            
        Returns: string met instructies (bijv. "vooruit, vooruit, links")
                 of None als de route niet gevonden is
        """
        if not self.connection or not self.connection.is_connected():
            print("[DB] Geen verbinding — kan instructies niet ophalen")
            return None

        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT instructies FROM waypoint "
                "WHERE van_attractie_id = %s AND naar_attractie_id = %s",
                (van_attractie_id, naar_attractie_id)
            )
            resultaat = cursor.fetchone()
            cursor.close()

            if resultaat:
                print(f"[DB] Instructies gevonden: {resultaat['instructies']}")
                return resultaat["instructies"]
            else:
                print(f"[DB] Geen route van {van_attractie_id} naar {naar_attractie_id}")
                return None
        except Error as e:
            print(f"[DB] Fout bij ophalen instructies: {e}")
            return None

    def get_station_id(self):
        """
        Zoekt het ID van het Trein depot / Hoofdstation.
        Dit is altijd de startlocatie van de robot.
        """
        if not self.connection or not self.connection.is_connected():
            return 1  # fallback

        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id FROM attractie "
                "WHERE naam LIKE '%depot%' OR naam LIKE '%station%' OR naam LIKE '%Hoofdstation%' "
                "LIMIT 1"
            )
            resultaat = cursor.fetchone()
            cursor.close()
            return resultaat["id"] if resultaat else 1
        except Error as e:
            print(f"[DB] Fout bij zoeken station: {e}")
            return 1

    def _fallback_attracties(self):
        """Fallback data als de database niet beschikbaar is."""
        return [
            {"id": 1, "naam": "Trein depot"},
            {"id": 2, "naam": "Reuzenrad"},
            {"id": 3, "naam": "Arcadehal"},
            {"id": 4, "naam": "Achtbaan"},
            {"id": 5, "naam": "Wildwaterbaan"},
            {"id": 6, "naam": "Vrijevaltoren"},
        ]

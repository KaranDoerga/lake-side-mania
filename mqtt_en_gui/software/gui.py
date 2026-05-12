# =============================================================
# gui.py — LSM Operator Interface (HMI)
# =============================================================
# De grafische gebruikersinterface waarmee de operator de
# shuttlebus (Shania) kan aansturen.
#
# Requirements verwerkt:
#   R1 (DP18): Bestemming selecteren op basis van attracties
#   R2 (DP18): Robot alleen aansturen bij status 'wachtende'
#   R3 (DP18): Huidige status weergeven
#   R4 (DP18): Ritpercentage met vertrek/aankomst
#   R5 (DP18): Robot selecteren
# =============================================================

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QComboBox,
    QGridLayout, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

import software.config as config
from software.mqtt_client import MQTTClient
from software.database import Database


class HMIVenster(QMainWindow):
    """Hoofdvenster van de LSM Operator Interface."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("LSM Operator Interface — Lake Side Mania")
        self.setFixedSize(520, 660)

        # State
        self.huidige_status = "wachtende"
        # Allow multiple ordered destinations
        self.geselecteerde_bestemmingen = []  # list of dicts: {"naam": ..., "id": ...}
        self._rit_loopt = False
        self._rit_bestemmingen_start = []  # snapshot of destinations when a rit is gestart
        self._rit_legs = []
        self._rit_current_leg = 0
        self._rit_publish_scheduled = False
        self.huidige_locatie = "Trein depot"
        self.huidige_locatie_id = 1
        self.attracties = []
        self.bestemming_knoppen = {}

        # Database verbinding
        self.db = Database()
        self.db.connect()
        self.attracties = self.db.get_attracties()
        self.huidige_locatie_id = self.db.get_station_id()

        # MQTT verbinding
        self.mqtt = MQTTClient()
        self.mqtt.status_ontvangen.connect(self._on_status_update)
        self.mqtt.percentage_ontvangen.connect(self._on_percentage_update)
        self.mqtt.verbinding_status.connect(self._on_mqtt_verbinding)
        self.mqtt.verbind()

        # UI opbouwen
        self._bouw_ui()
        self._update_status_weergave()
        self._update_start_knop()
        self._update_bestemming_knoppen()

    def _bouw_ui(self):
        """Bouwt de volledige gebruikersinterface op."""
        centraal_widget = QWidget()
        self.setCentralWidget(centraal_widget)
        hoofdlayout = QVBoxLayout(centraal_widget)
        hoofdlayout.setSpacing(12)
        hoofdlayout.setContentsMargins(16, 16, 16, 16)

        # === Titelbalk ===
        titel = QLabel("Robot Control Panel")
        titel.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        titel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hoofdlayout.addWidget(titel)

        # === MQTT verbindingsindicator ===
        self.mqtt_label = QLabel("MQTT: Verbinden...")
        self.mqtt_label.setStyleSheet(
            "color: #f59e0b; font-size: 11px; padding: 2px 8px;"
        )
        self.mqtt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hoofdlayout.addWidget(self.mqtt_label)

        # === R5: Robot selectie ===
        robot_frame = QFrame()
        robot_frame.setStyleSheet(
            "QFrame { border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; }"
        )
        robot_layout = QHBoxLayout(robot_frame)
        robot_layout.setContentsMargins(8, 4, 8, 4)

        robot_label = QLabel("Robot:")
        robot_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        robot_layout.addWidget(robot_label)

        self.robot_selector = QComboBox()
        for robot in config.ROBOTS:
            display_naam = "Robot 1 (Shania)" if robot == "robot1" else f"Robot {robot[-1]}"
            self.robot_selector.addItem(display_naam, robot)
        self.robot_selector.currentIndexChanged.connect(self._on_robot_gewijzigd)
        self.robot_selector.setStyleSheet("padding: 4px 8px; font-size: 12px;")
        robot_layout.addWidget(self.robot_selector)

        hoofdlayout.addWidget(robot_frame)

        # === R3: Status weergave ===
        self.status_label = QLabel("WACHTENDE")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.status_label.setMinimumHeight(50)
        hoofdlayout.addWidget(self.status_label)

        # === R1: Bestemmingen selecteren ===
        bestemming_label = QLabel("Selecteer bestemming:")
        bestemming_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        hoofdlayout.addWidget(bestemming_label)

        bestemming_grid = QGridLayout()
        bestemming_grid.setSpacing(6)

        kolommen = 3
        rij = 0
        kolom = 0

        for attractie in self.attracties:
            naam = attractie["naam"]
            attractie_id = attractie["id"]

            knop = QPushButton(naam)
            knop.setCheckable(True)
            knop.setMinimumHeight(40)
            knop.setFont(QFont("Segoe UI", 10))
            knop.setStyleSheet(self._bestemming_knop_stijl(False, False))
            knop.clicked.connect(
                lambda checked, n=naam, aid=attractie_id: self._on_bestemming_gekozen(n, aid)
            )

            self.bestemming_knoppen[naam] = {
                "knop": knop,
                "id": attractie_id
            }

            bestemming_grid.addWidget(knop, rij, kolom)
            kolom += 1
            if kolom >= kolommen:
                kolom = 0
                rij += 1

        hoofdlayout.addLayout(bestemming_grid)

        # === R2: Start Rit knop ===
        self.start_knop = QPushButton("Start Rit")
        self.start_knop.setMinimumHeight(48)
        self.start_knop.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.start_knop.clicked.connect(self._on_start_rit)
        hoofdlayout.addWidget(self.start_knop)

        # === Foutmelding label ===
        self.fout_label = QLabel("")
        self.fout_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.fout_label.setStyleSheet("color: #ef4444; font-size: 11px;")
        hoofdlayout.addWidget(self.fout_label)

        # === R4: Ritvoortgang ===
        voortgang_frame = QFrame()
        voortgang_frame.setStyleSheet(
            "QFrame { background: #f8fafc; border: 1px solid #e2e8f0; "
            "border-radius: 8px; padding: 10px; }"
        )
        voortgang_layout = QVBoxLayout(voortgang_frame)
        voortgang_layout.setSpacing(6)

        # Percentage label
        percentage_rij = QHBoxLayout()
        voortgang_titel = QLabel("Ritvoortgang")
        voortgang_titel.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        voortgang_titel.setStyleSheet("color: #64748b; border: none;")
        percentage_rij.addWidget(voortgang_titel)

        percentage_rij.addStretch()

        self.percentage_label = QLabel("0%")
        self.percentage_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.percentage_label.setStyleSheet("color: #1e293b; border: none;")
        percentage_rij.addWidget(self.percentage_label)

        voortgang_layout.addLayout(percentage_rij)

        # Voortgangsbalk
        self.voortgang_bar = QProgressBar()
        self.voortgang_bar.setRange(0, 100)
        self.voortgang_bar.setValue(0)
        self.voortgang_bar.setTextVisible(False)
        self.voortgang_bar.setMaximumHeight(10)
        self.voortgang_bar.setStyleSheet(
            "QProgressBar { background: #e2e8f0; border: none; border-radius: 5px; }"
            "QProgressBar::chunk { background: #3b82f6; border-radius: 5px; }"
        )
        voortgang_layout.addWidget(self.voortgang_bar)

        # Vertrek en bestemming labels
        locatie_rij = QHBoxLayout()

        self.vertrek_label = QLabel("Vertrek: Trein depot")
        self.vertrek_label.setFont(QFont("Segoe UI", 10))
        self.vertrek_label.setStyleSheet("color: #64748b; border: none;")
        locatie_rij.addWidget(self.vertrek_label)

        locatie_rij.addStretch()

        self.bestemming_label = QLabel("Bestemming: —")
        self.bestemming_label.setFont(QFont("Segoe UI", 10))
        self.bestemming_label.setStyleSheet("color: #64748b; border: none;")
        locatie_rij.addWidget(self.bestemming_label)

        voortgang_layout.addLayout(locatie_rij)

        hoofdlayout.addWidget(voortgang_frame)
        hoofdlayout.addStretch()

    # ================================================================
    # Event handlers
    # ================================================================

    def _on_bestemming_gekozen(self, naam, attractie_id):
        """Verwerkt de selectie van een bestemming (R1)."""
        # Toggle selection in ordered list. Clicking adds to end, clicking again removes.
        bestaande_index = next((i for i, b in enumerate(self.geselecteerde_bestemmingen) if b["naam"] == naam), None)

        if bestaande_index is not None:
            # Remove from ordered list
            self.geselecteerde_bestemmingen.pop(bestaande_index)
            knop = self.bestemming_knoppen[naam]["knop"]
            knop.setChecked(False)
            knop.setStyleSheet(self._bestemming_knop_stijl(False, False))
        else:
            # Append to ordered list
            self.geselecteerde_bestemmingen.append({"naam": naam, "id": attractie_id})
            knop = self.bestemming_knoppen[naam]["knop"]
            knop.setChecked(True)
            knop.setStyleSheet(self._bestemming_knop_stijl(True, False))

        # Update bestemmingslabel to show ordered list
        if not self.geselecteerde_bestemmingen:
            self.bestemming_label.setText("Bestemming: —")
        else:
            namen = [b["naam"] for b in self.geselecteerde_bestemmingen]
            self.bestemming_label.setText("Bestemming: " + " → ".join(namen))

        self._update_start_knop()

    def _on_start_rit(self):
        """
        Start de rit naar de geselecteerde bestemming (R2).
        Haalt instructies op uit de database en publiceert ze via MQTT.
        """
        # R2: Controleer of status 'wachtende' is
        if self.huidige_status != "wachtende":
            self.fout_label.setText("Kan niet starten — robot is niet wachtende")
            return

        if not self.geselecteerde_bestemmingen:
            self.fout_label.setText("Selecteer eerst minstens één bestemming")
            return

        # Build legs (one instruction string per leg) from the ordered destinations.
        legs = []
        vorige_id = self.huidige_locatie_id
        for bestemming in self.geselecteerde_bestemmingen:
            naar_id = bestemming["id"]
            instructies = self.db.get_waypoint_instructies(vorige_id, naar_id)
            if instructies is None:
                QMessageBox.warning(
                    self,
                    "Geen route",
                    f"Geen route gevonden van {vorige_id} naar {naar_id}.\n\n"
                    "Controleer of de waypoint-tabel correct is ingevuld."
                )
                return
            legs.append(instructies)
            vorige_id = naar_id

        if not legs:
            self.fout_label.setText("Geen geldige route gevonden")
            return

        # Store legs and start with the first leg. Legs are sent sequentially —
        # when the robot reports 'wachtende' after finishing a leg, the GUI will
        # publish the next leg automatically.
        self._rit_legs = legs
        self._rit_current_leg = 0
        self._rit_bestemmingen_start = list(self.geselecteerde_bestemmingen)
        self._rit_loopt = True

        # Publish first leg
        eerste = self._rit_legs[0]
        self.mqtt.publiceer_navigatie(eerste)
        self.fout_label.setText("")

        # Update labels
        self.vertrek_label.setText(f"Vertrek: {self.huidige_locatie}")
        namen = [b["naam"] for b in self.geselecteerde_bestemmingen]
        self.bestemming_label.setText("Bestemming: " + " → ".join(namen))

        print(f"[GUI] Rit gestart: {self.huidige_locatie} → {' -> '.join(namen)}")
        print(f"[GUI] Eerste leg gepubliceerd: {eerste}")

    def _on_robot_gewijzigd(self, index):
        """Wisselt de actieve robot (R5)."""
        robot_id = self.robot_selector.currentData()
        self.mqtt.wissel_robot(robot_id)
        print(f"[GUI] Robot gewisseld naar: {robot_id}")

    # ================================================================
    # MQTT signal handlers (worden aangeroepen vanuit MQTT thread)
    # ================================================================

    def _on_status_update(self, status):
        """Verwerkt een statusupdate van de robot (R3)."""
        vorige_status = self.huidige_status
        self.huidige_status = status
        self._update_status_weergave()
        self._update_start_knop()
        self._update_bestemming_knoppen()

        # Only advance legs when robot transitions from 'rijdende' to 'wachtende'
        if self._rit_loopt and vorige_status == "rijdende" and status == "wachtende":
            # Move to the next leg index and schedule publishing after a short delay
            # to allow the GUI/robot to stabilise (robot already performed 180°
            # before emitting 'wachtende', but a short delay is harmless).
            self._rit_current_leg += 1

            if self._rit_current_leg < len(self._rit_legs):
                if not self._rit_publish_scheduled:
                    # Schedule publishing the next leg after 200ms on the Qt main thread
                    self._rit_publish_scheduled = True
                    QTimer.singleShot(200, lambda: self._publish_leg(self._rit_current_leg))
            else:
                # All legs done: update location to last destination and clear state
                if self._rit_bestemmingen_start:
                    laatste = self._rit_bestemmingen_start[-1]
                    self.huidige_locatie = laatste["naam"]
                    self.huidige_locatie_id = laatste["id"]

                for b in list(self.geselecteerde_bestemmingen):
                    knop = self.bestemming_knoppen[b["naam"]]["knop"]
                    knop.setChecked(False)
                    knop.setStyleSheet(self._bestemming_knop_stijl(False, False))

                self.geselecteerde_bestemmingen = []
                self._rit_bestemmingen_start = []
                self._rit_legs = []
                self._rit_current_leg = 0
                self._rit_loopt = False
                self._rit_publish_scheduled = False
                self._update_bestemming_knoppen()
                self.bestemming_label.setText("Bestemming: —")

    def _publish_leg(self, index):
        """Publish the leg at index if trip is still active and index valid."""
        # Reset scheduled flag
        self._rit_publish_scheduled = False
        if not self._rit_loopt:
            return
        if 0 <= index < len(self._rit_legs):
            volgende = self._rit_legs[index]
            print(f"[GUI] (delayed) Publiceer leg {index + 1}/{len(self._rit_legs)}: {volgende}")
            self.mqtt.publiceer_navigatie(volgende)

    def _on_percentage_update(self, percentage):
        """Verwerkt een percentageupdate van de robot (R4)."""
        self.voortgang_bar.setValue(percentage)
        self.percentage_label.setText(f"{percentage}%")

    def _on_mqtt_verbinding(self, verbonden):
        """Werkt de MQTT verbindingsindicator bij."""
        if verbonden:
            self.mqtt_label.setText("MQTT: Verbonden ✓")
            self.mqtt_label.setStyleSheet(
                "color: #22c55e; font-size: 11px; padding: 2px 8px;"
            )
        else:
            self.mqtt_label.setText("MQTT: Niet verbonden ✗")
            self.mqtt_label.setStyleSheet(
                "color: #ef4444; font-size: 11px; padding: 2px 8px;"
            )

    # ================================================================
    # UI update methoden
    # ================================================================

    def _update_status_weergave(self):
        """Werkt de statusweergave bij op basis van de huidige status (R3)."""
        status_stijlen = {
            "wachtende": ("WACHTENDE", "#22c55e", "#fff"),
            "rijdende":  ("RIJDENDE",  "#f59e0b", "#fff"),
            "fout":      ("FOUT",      "#ef4444", "#fff"),
        }
        tekst, achtergrond, kleur = status_stijlen.get(
            self.huidige_status, ("ONBEKEND", "#6b7280", "#fff")
        )
        self.status_label.setText(tekst)
        self.status_label.setStyleSheet(
            f"background-color: {achtergrond}; color: {kleur}; "
            f"border-radius: 8px; padding: 8px;"
        )

    def _update_start_knop(self):
        """
        Werkt de Start Rit knop bij (R2).
        De knop is alleen actief als status 'wachtende' is EN
        een bestemming is geselecteerd.
        """
        kan_starten = (
            self.huidige_status == "wachtende"
            and self.geselecteerde_bestemmingen is not None
        )
        self.start_knop.setEnabled(kan_starten)

        if kan_starten:
            self.start_knop.setStyleSheet(
                "QPushButton { background-color: #16a34a; color: white; "
                "border: none; border-radius: 8px; }"
                "QPushButton:hover { background-color: #15803d; }"
            )
            self.fout_label.setText("")
        else:
            self.start_knop.setStyleSheet(
                "QPushButton { background-color: #d1d5db; color: #9ca3af; "
                "border: none; border-radius: 8px; }"
            )
            if self.huidige_status != "wachtende":
                self.fout_label.setText(
                    f'Robot kan niet aangestuurd worden — status is "{self.huidige_status}"'
                )

    def _update_bestemming_knoppen(self):
        """Schakelt bestemmingsknoppen uit tijdens het rijden of voor de huidige locatie."""
        is_rijdend = self.huidige_status == "rijdende"
        for naam, data in self.bestemming_knoppen.items():
            knop = data["knop"]
            is_geselecteerd = naam == self.geselecteerde_bestemmingen
            is_huidige_locatie = data["id"] == self.huidige_locatie_id
            uitgeschakeld = is_rijdend or is_huidige_locatie
            knop.setEnabled(not uitgeschakeld)
            knop.setStyleSheet(
                self._bestemming_knop_stijl(is_geselecteerd, uitgeschakeld)
            )

    def _bestemming_knop_stijl(self, geselecteerd, uitgeschakeld):
        """Genereert de stylesheet voor een bestemmingsknop."""
        if uitgeschakeld:
            return (
                "QPushButton { background-color: #f1f5f9; color: #94a3b8; "
                "border: 1px solid #e2e8f0; border-radius: 6px; }"
            )
        if geselecteerd:
            return (
                "QPushButton { background-color: #3b82f6; color: white; "
                "border: 2px solid #2563eb; border-radius: 6px; }"
            )
        return (
            "QPushButton { background-color: white; color: #374151; "
            "border: 1px solid #d1d5db; border-radius: 6px; }"
            "QPushButton:hover { background-color: #f1f5f9; border-color: #9ca3af; }"
        )

    # ================================================================
    # Afsluiten
    # ================================================================

    def closeEvent(self, event):
        """Ruimt verbindingen op bij het sluiten van het venster."""
        self.mqtt.verbreek()
        self.db.disconnect()
        event.accept()

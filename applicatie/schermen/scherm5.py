from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QGraphicsView, QGraphicsScene, QGraphicsEllipseItem, QGraphicsTextItem
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QBrush, QColor, QPen
from .nav_menu import NavMenu
from db.database_functions import Database


class Scherm5(QWidget):
    """Interactieve kaart die attracties, shuttlebus locatie, wachttijden en bezetting toont."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()
        self.attractions = []
        self.shuttle_pos = QPointF(10, 10)  # Standaard positie

        layout = QVBoxLayout()

        # Titel
        title = QLabel("Interactieve plattegrond")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(title)

        # Kaart weergave
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setFixedSize(320, 400)  # Pas mobiel scherm
        layout.addWidget(self.view)

        # Bezetting label
        self.occupancy_label = QLabel("Shuttlebus bezettingsgraad: 0%")
        layout.addWidget(self.occupancy_label)

        layout.addStretch(1)

        # Voeg onderste navigatiemenu toe
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

        self.load_attractions()
        self.update_map()

        # Auto-ververs elke 5 seconden
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_map)
        self.timer.start(5000)

    def load_attractions(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam, x, y, wachttijd_minuten FROM attractie")
        self.attractions = cur.fetchall()

    def update_map(self):
        self.scene.clear()

        # Teken attracties
        for attr_id, naam, x, y, wachttijd in self.attractions:
            # Attractie als cirkel
            ellipse = QGraphicsEllipseItem(x-10, y-10, 20, 20)
            ellipse.setBrush(QBrush(QColor("blue")))
            ellipse.setPen(QPen(QColor("black")))
            self.scene.addItem(ellipse)

            # Naam en wachttijd
            text = QGraphicsTextItem(f"{naam}\nWacht: {wachttijd} min")
            text.setPos(x-20, y+15)
            self.scene.addItem(text)

        # Teken shuttlebus
        self.update_shuttle_position()
        shuttle = QGraphicsEllipseItem(self.shuttle_pos.x()-15, self.shuttle_pos.y()-15, 30, 30)
        shuttle.setBrush(QBrush(QColor("red")))
        shuttle.setPen(QPen(QColor("black")))
        self.scene.addItem(shuttle)

        shuttle_text = QGraphicsTextItem("Shuttlebus")
        shuttle_text.setPos(self.shuttle_pos.x()-20, self.shuttle_pos.y()+20)
        self.scene.addItem(shuttle_text)

        # Update bezetting
        self.update_occupancy()

    def update_shuttle_position(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT huidige_attractie_id FROM trein WHERE id = 1")
        row = cur.fetchone()
        if row and row[0]:
            attr_id = row[0]
            cur.execute("SELECT x, y FROM attractie WHERE id = ?", (attr_id,))
            pos = cur.fetchone()
            if pos:
                self.shuttle_pos = QPointF(pos[0], pos[1])

    def update_occupancy(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT capaciteit_totaal FROM trein WHERE id = 1")
        row = cur.fetchone()
        if row:
            capacity = row[0]
            # Count checked-in plans (assuming each plan is one group/person)
            cur.execute("SELECT COUNT(*) FROM reisplan WHERE ingecheckt_trein_id = 1")
            occupied = cur.fetchone()[0]
            percentage = int((occupied / capacity) * 100) if capacity > 0 else 0
            self.occupancy_label.setText(f"Shuttlebus bezettingsgraad: {percentage}%")
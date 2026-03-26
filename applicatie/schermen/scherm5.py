from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QBrush, QColor, QPen

from .map_window import MapWidget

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

        # Interactive map widget using images/plattegrond.png
        map_widget = MapWidget(self.main_window)
        # make the map expand to fill available space
        map_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(map_widget, 1)

        # Voeg onderste navigatiemenu toe
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)
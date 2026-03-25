from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt


class NavMenu(QWidget):
    """Reusable bottom navigation menu with 3 buttons: Home, Map, Settings.

    Pass the main_window instance so the buttons can call main_window.toon_pagina(...).
    """
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window

        layout = QHBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_home = QPushButton("Home")
        btn_map = QPushButton("Kaart")
        btn_settings = QPushButton("Instellingen")

        # Slightly larger touch targets for mobile
        for b in (btn_home, btn_map, btn_settings):
            b.setMinimumHeight(48)
            b.setStyleSheet("font-size:14px; padding:8px;")

        btn_home.clicked.connect(self.go_home)
        btn_map.clicked.connect(self.go_map)
        btn_settings.clicked.connect(self.go_settings)

        layout.addWidget(btn_home)
        layout.addWidget(btn_map)
        layout.addWidget(btn_settings)

        self.setLayout(layout)

    def go_home(self):
        self.main_window.toon_pagina(self.main_window.scherm3)

    def go_map(self):
        # scherm2 is used for map/route planning
        self.main_window.toon_pagina(self.main_window.scherm2)

    def go_settings(self):
        self.main_window.toon_pagina(self.main_window.scherm1)

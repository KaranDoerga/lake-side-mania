from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt


class NavMenu(QWidget):
    """Herbruikbare onderste navigatiemenu met 4 knoppen: Home, Reisplan, Inchecken/Uitchecken, Mijn LSM.

    Geef de main_window instantie door zodat de knoppen main_window.toon_pagina(...) kunnen aanroepen.
    """
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window

        layout = QHBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_home = QPushButton("Home")
        btn_map = QPushButton("Reisplan")
        btn_check = QPushButton("Inchecken/Uitchecken")
        btn_settings = QPushButton("Mijn LSM")
        btn_operator = QPushButton("Operator")

        # Iets grotere aanraakdoelen voor mobiel
        for b in (btn_home, btn_map, btn_check, btn_settings, btn_operator):
            b.setMinimumHeight(48)
            b.setStyleSheet("font-size:14px; padding:8px;")

        btn_home.clicked.connect(self.go_home)
        btn_map.clicked.connect(self.go_map)
        btn_check.clicked.connect(self.go_check)
        btn_settings.clicked.connect(self.go_settings)
        btn_operator.clicked.connect(self.go_operator)

        layout.addWidget(btn_home)
        layout.addWidget(btn_map)
        layout.addWidget(btn_check)
        layout.addWidget(btn_settings)
        layout.addWidget(btn_operator)

        self.setLayout(layout)

    def go_home(self):
        self.main_window.toon_pagina(self.main_window.startscherm)

    def go_map(self):
        # scherm2 wordt gebruikt voor reisplan samenstelling
        self.main_window.toon_pagina(self.main_window.scherm2)

    def go_check(self):
        self.main_window.toon_pagina(self.main_window.scherm4)

    def go_settings(self):
        self.main_window.toon_pagina(self.main_window.scherm1)

    def go_operator(self):
        self.main_window.toon_pagina(self.main_window.scherm6)

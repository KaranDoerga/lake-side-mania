from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt
from .nav_menu import NavMenu


class Scherm1(QWidget):
    """Repurposed as a simple Settings screen with a back button."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        layout = QVBoxLayout()

        lbl = QLabel("Instellingen")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(lbl)

        # Example settings placeholder
        layout.addWidget(QLabel("Hier kun je instellingen toevoegen."))

        # Back button to return to the start screen
        btn_back = QPushButton("Terug")
        btn_back.clicked.connect(self.naar_start)
        layout.addWidget(btn_back)

        layout.addStretch(1)

        # Add bottom navigation menu
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

    def naar_start(self):
        self.main_window.toon_pagina(self.main_window.startscherm)

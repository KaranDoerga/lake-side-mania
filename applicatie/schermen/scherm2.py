from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from .nav_menu import NavMenu

class Scherm2(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Dit is scherm 2"))

        btn_naar_scherm3 = QPushButton("Naar scherm 3")
        btn_naar_scherm3.clicked.connect(self.open_scherm)
        layout.addWidget(btn_naar_scherm3)

        # Push nav to the bottom
        layout.addStretch(1)

        # Add bottom navigation menu
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

    def open_scherm(self):
        self.main_window.toon_pagina(self.main_window.scherm3)

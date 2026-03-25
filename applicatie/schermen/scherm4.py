from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QFrame,
    QSizePolicy,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from .nav_menu import NavMenu


class Scherm4(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.rating = 0

        root = QVBoxLayout()
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        # Title
        title = QLabel("Mijn LSM")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:24px; font-weight:600;")
        root.addWidget(title)

        # Central rounded panel
        panel = QFrame()
        panel.setObjectName("ratingPanel")
        panel.setStyleSheet(
            "QFrame#ratingPanel{background: white; border-radius:20px; padding:18px;}"
        )
        panel_layout = QVBoxLayout()
        panel_layout.setSpacing(10)

        heading = QLabel("Hoe was uw rit?")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size:16px;")
        panel_layout.addWidget(heading)

        # Stars row
        stars_row = QHBoxLayout()
        stars_row.setSpacing(6)
        stars_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.star_buttons = []
        for i in range(1, 6):
            btn = QPushButton("★")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFlat(True)
            btn.setStyleSheet(self._star_style(active=False))
            btn.setProperty("value", i)
            btn.clicked.connect(self._on_star_clicked)
            btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            btn.setFixedSize(44, 44)
            self.star_buttons.append(btn)
            stars_row.addWidget(btn)

        panel_layout.addLayout(stars_row)

        # Comment box
        comment = QTextEdit()
        comment.setPlaceholderText("Opmerkingen over rit")
        comment.setFixedHeight(90)
        comment.setStyleSheet(
            "QTextEdit{border:2px solid #DDD; border-radius:10px; padding:8px; font-size:14px;}"
        )
        self.comment = comment
        panel_layout.addWidget(comment)

        # Submit button
        submit = QPushButton("Versturen")
        submit.setCursor(Qt.CursorShape.PointingHandCursor)
        submit.setFixedHeight(40)
        submit.setStyleSheet(
            "QPushButton{background-color:#A9E6A4; color:#fff; border-radius:8px; font-size:15px;}"
        )
        submit.clicked.connect(self._on_submit)
        panel_layout.addWidget(submit)

        panel.setLayout(panel_layout)
        root.addWidget(panel, stretch=1)

        # Push nav to the bottom
        root.addStretch(1)

        # Add bottom navigation menu
        nav = NavMenu(self.main_window)
        root.addWidget(nav)

        self.setLayout(root)

    def _star_style(self, active: bool) -> str:
        if active:
            return (
                "QPushButton{font-size:22px; color: #FFD700; background:transparent; border:none;}"
            )
        return (
            "QPushButton{font-size:22px; color: #E6E6E6; background:transparent; border:none;}"
        )

    def _on_star_clicked(self):
        sender = self.sender()
        if not sender:
            return
        value = int(sender.property("value"))
        self.rating = value
        # update visuals
        for btn in self.star_buttons:
            val = int(btn.property("value"))
            btn.setStyleSheet(self._star_style(active=(val <= self.rating)))

    def _on_submit(self):
        tekst = self.comment.toPlainText().strip()
        # If no rating and no comment -> go straight to home without popup and no console output
        if self.rating == 0 and not tekst:
            self.main_window.toon_pagina(self.main_window.scherm3)
            return

        # Otherwise show thank-you popup, then return to home when dismissed
        QMessageBox.information(self, "Bedankt", "Bedankt voor uw feedback")

        # clear and reset UI, then navigate home
        self.comment.setPlainText("")
        for btn in self.star_buttons:
            btn.setStyleSheet(self._star_style(active=False))
        self.rating = 0
        self.main_window.toon_pagina(self.main_window.scherm3)

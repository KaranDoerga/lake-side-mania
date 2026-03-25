from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QFrame,
    QSizePolicy,
    QDialog,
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
        title.setObjectName("screenTitle")
        root.addWidget(title)

        # Central rounded panel
        panel = QFrame()
        panel.setObjectName("ratingPanel")
        panel_layout = QVBoxLayout()
        panel_layout.setSpacing(10)

        heading = QLabel("Hoe was uw rit?")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setObjectName("heading")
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
            btn.setProperty("star", "true")
            btn.setProperty("active", "false")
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
        comment.setObjectName("commentBox")
        self.comment = comment
        panel_layout.addWidget(comment)

        # Submit button
        submit = QPushButton("Versturen")
        submit.setCursor(Qt.CursorShape.PointingHandCursor)
        submit.setFixedHeight(40)
        submit.setObjectName("submitButton")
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

    def _on_star_clicked(self):
        sender = self.sender()
        if not sender:
            return
        value = int(sender.property("value"))
        self.rating = value
        # update visuals by toggling the 'active' property so QSS applies
        for btn in self.star_buttons:
            val = int(btn.property("value"))
            if val <= self.rating:
                btn.setProperty("active", "true")
            else:
                btn.setProperty("active", "false")
            # refresh stylesheet
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.update()

    def _on_submit(self):
        tekst = self.comment.toPlainText().strip()
        # If no rating and no comment -> go straight to home without popup and no console output
        if self.rating == 0 and not tekst:
            self.main_window.toon_pagina(self.main_window.startscherm)
            return

        # Otherwise show thank-you popup (custom QDialog to center the OK button)
        dlg = QDialog(self)
        dlg.setWindowTitle("Bedankt")
        dlg.setModal(True)
        dlg_layout = QVBoxLayout()
        dlg_layout.setContentsMargins(20, 16, 20, 16)
        dlg_layout.setSpacing(12)

        label = QLabel("Bedankt voor uw feedback!")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        label.setWordWrap(True)
        dlg_layout.addStretch(1)
        dlg_layout.addWidget(label)
        dlg_layout.addStretch(1)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        ok_btn = QPushButton("OK")
        ok_btn.setFixedWidth(120)
        ok_btn.setFixedHeight(36)
        ok_btn.setObjectName("okButton")
        ok_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(ok_btn)
        btn_row.addStretch(1)

        dlg_layout.addLayout(btn_row)
        dlg.setLayout(dlg_layout)

        dlg.exec()

        # Log feedback to console (only reached when there was rating/comment)
        print(f"Rating: {self.rating}, Opmerking: {tekst}")

        # clear and reset UI, then navigate home
        self.comment.setPlainText("")
        for btn in self.star_buttons:
            btn.setProperty("active", "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.update()
        self.rating = 0
        self.main_window.toon_pagina(self.main_window.startscherm)

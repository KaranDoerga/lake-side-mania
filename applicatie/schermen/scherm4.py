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
    QComboBox,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from .nav_menu import NavMenu
from db.database_functions import Database


class Scherm4(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()
        self.rating = 0

        root = QVBoxLayout()
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)

        # Titel
        title = QLabel("Uitchecken & feedback")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setObjectName("screenTitle")
        root.addWidget(title)

        # Uitchecken sectie
        checkout_layout = QHBoxLayout()
        checkout_layout.addWidget(QLabel("Selecteer ingecheckt plan:"))
        self.plan_combo = QComboBox()
        self.load_checkedin_plans()
        checkout_layout.addWidget(self.plan_combo)
        root.addLayout(checkout_layout)

        btn_checkout = QPushButton("Uitchecken")
        btn_checkout.clicked.connect(self.outcheck)
        root.addWidget(btn_checkout)

        self.checkout_status = QLabel("")
        root.addWidget(self.checkout_status)

        # Feedback paneel
        panel = QFrame()
        panel.setObjectName("ratingPanel")
        panel_layout = QVBoxLayout()
        panel_layout.setSpacing(10)

        heading = QLabel("Hoe was uw rit?")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setObjectName("heading")
        panel_layout.addWidget(heading)

        # Sterren rij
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

        # Opmerking vak
        comment = QTextEdit()
        comment.setPlaceholderText("Opmerkingen over rit")
        comment.setFixedHeight(90)
        comment.setObjectName("commentBox")
        self.comment = comment
        panel_layout.addWidget(comment)

        # Verstuur feedback knop
        submit = QPushButton("Versturen")
        submit.setCursor(Qt.CursorShape.PointingHandCursor)
        submit.setFixedHeight(40)
        submit.setObjectName("submitButton")
        submit.clicked.connect(self._on_submit)
        panel_layout.addWidget(submit)

        panel.setLayout(panel_layout)
        root.addWidget(panel, stretch=1)

        # Push nav naar de bodem
        root.addStretch(1)

        # Add navigatie menu onderaan
        nav = NavMenu(self.main_window)
        root.addWidget(nav)

        self.setLayout(root)

    def refresh(self):
        self.load_checkedin_plans()
        self.checkout_status.setText("")

    def load_checkedin_plans(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam, ingecheckt_trein_id FROM reisplan")
        plans = cur.fetchall()
        self.plan_combo.clear()
        self.plan_combo.addItem("<Geen geselecteerd>", None)

        selected_index = -1
        for plan_id, name, train_id in plans:
            label = f"{name}"
            if train_id is not None:
                label += " (ingecheckt)"
            self.plan_combo.addItem(label, plan_id)
            if selected_index == -1 and train_id is not None:
                selected_index = self.plan_combo.count() - 1

        if selected_index != -1:
            self.plan_combo.setCurrentIndex(selected_index)

    def outcheck(self):
        plan_id = self.plan_combo.currentData()
        if plan_id is None:
            QMessageBox.warning(self, "Fout", "Selecteer eerst een reisplan.")
            return

        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT ingecheckt_trein_id FROM reisplan WHERE id = ?", (plan_id,))
        row = cur.fetchone()
        if not row or row[0] is None:
            QMessageBox.information(self, "Info", "Dit reisplan is niet ingecheckt.")
            return

        # 1) verwijder huidige attractie uit reisplan als deze bestaat
        cur.execute("SELECT huidige_attractie_id FROM trein WHERE id = 1")
        row = cur.fetchone()
        if row and row[0] is not None:
            huidige = row[0]
            cur.execute(
                "DELETE FROM reisplan_attractie WHERE reisplan_id = ? AND attractie_id = ?",
                (plan_id, huidige),
            )

        # 2) uitcheck plan (geef treinnul)
        cur.execute("UPDATE reisplan SET ingecheckt_trein_id = NULL WHERE id = ?", (plan_id,))
        con.commit()

        self.checkout_status.setText("Plan succesvol uitgecheckt en huidige attractie verwijderd.")
        self.load_checkedin_plans()

    def _on_star_clicked(self):
        sender = self.sender()
        if not sender:
            return
        value = int(sender.property("value"))
        self.rating = value
        # update visuals 
        for btn in self.star_buttons:
            val = int(btn.property("value"))
            btn.setProperty("active", "true" if val <= self.rating else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.update()

    def _on_submit(self):
        tekst = self.comment.toPlainText().strip()
        # Als geen rating + geen commentaar -> terug naar start
        if self.rating == 0 and not tekst:
            self.main_window.toon_pagina(self.main_window.startscherm)
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Bedankt")
        dlg.setModal(True)
        dlg_layout = QVBoxLayout()
        dlg_layout.setContentsMargins(20, 16, 20, 16)
        dlg_layout.setSpacing(12)

        label = QLabel("Bedankt voor uw feedback!")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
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

        print(f"Rating: {self.rating}, Opmerking: {tekst}")

        self.comment.setPlainText("")
        for btn in self.star_buttons:
            btn.setProperty("active", "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.update()
        self.rating = 0

        self.main_window.toon_pagina(self.main_window.startscherm)

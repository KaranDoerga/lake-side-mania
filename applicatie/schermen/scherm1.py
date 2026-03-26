from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox, QHBoxLayout, QMessageBox, QTextEdit, QFrame
from PyQt6.QtCore import Qt, QTimer
from .nav_menu import NavMenu
from db.database_functions import Database


class Scherm1(QWidget):
    """MijnLSM pagina: nieuws en shuttlebus faciliteitenreserveringen."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()

        layout = QVBoxLayout()

        # Titel
        title = QLabel("Mijn LSM")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(title)

        # Nieuws sectie
        layout.addWidget(QLabel("Laatste nieuws:"))
        self.news_layout = QVBoxLayout()
        self.load_news()
        layout.addLayout(self.news_layout)

        # Plan selectie voor reserveringen
        plan_layout = QHBoxLayout()
        plan_layout.addWidget(QLabel("Selecteer reisplan voor reserveringen:"))
        self.plan_combo = QComboBox()
        self.load_plans()
        plan_layout.addWidget(self.plan_combo)
        layout.addLayout(plan_layout)

        # Reserveringsknoppen
        res_layout = QVBoxLayout()
        res_layout.addWidget(QLabel("Reserveer shuttlebus faciliteiten:"))

        self.reserve_disabled_btn = QPushButton("Reserveer mindervalidenplaats")
        self.reserve_disabled_btn.clicked.connect(lambda: self.reserve_facility("mindervalidenplaats"))
        res_layout.addWidget(self.reserve_disabled_btn)

        self.reserve_stroller_btn = QPushButton("Reserveer ruimte voor kinderwagen/rolstoel")
        self.reserve_stroller_btn.clicked.connect(lambda: self.reserve_facility("kinderwagen/rolstoel"))
        res_layout.addWidget(self.reserve_stroller_btn)

        layout.addLayout(res_layout)

        # Status
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        # Voeg onderste navigatiemenu toe
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

        # Auto-ververs elke 5 seconden
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(5000)

    def refresh(self):
        self.load_news()
        self.load_plans()

    def load_news(self):
        # Wis bestaande nieuws
        for i in reversed(range(self.news_layout.count())):
            widget = self.news_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT titel, inhoud FROM nieuws ORDER BY gepubliceerd_op DESC LIMIT 3")
        news_items = cur.fetchall()

        if not news_items:
            self.news_layout.addWidget(QLabel("Geen nieuws beschikbaar."))
        else:
            for titel, inhoud in news_items:
                news_frame = QFrame()
                news_frame.setFrameStyle(QFrame.Shape.Box)
                news_layout = QVBoxLayout()
                news_layout.addWidget(QLabel(f"<b>{titel}</b>"))
                content_label = QLabel(inhoud)
                content_label.setWordWrap(True)
                news_layout.addWidget(content_label)
                news_frame.setLayout(news_layout)
                self.news_layout.addWidget(news_frame)

    def load_plans(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam FROM reisplan")
        plans = cur.fetchall()
        self.plan_combo.clear()
        self.plan_combo.addItem("<Geen geselecteerd>", None)
        for plan_id, name in plans:
            self.plan_combo.addItem(name, plan_id)

    def reserve_facility(self, facility_type):
        plan_id = self.plan_combo.currentData()
        if plan_id is None:
            QMessageBox.warning(self, "Fout", "Selecteer eerst een reisplan.")
            return

        con = self.db.connection()
        cur = con.cursor()

        # Check of plan is ingecheked 
        cur.execute("SELECT ingecheckt_trein_id FROM reisplan WHERE id = ?", (plan_id,))
        row = cur.fetchone()
        if row and row[0] is not None:
            QMessageBox.warning(self, "Fout", "Kan niet reserveren voor een ingecheckt reisplan.")
            return

        # Check if het al gereserveerd is
        cur.execute("SELECT id FROM reservering WHERE reisplan_id = ? AND \"type\" = ?", (plan_id, facility_type))
        if cur.fetchone():
            QMessageBox.information(self, "Info", f"{facility_type} is al gereserveerd voor dit plan.")
            return

        # Reserve
        cur.execute("INSERT INTO reservering (reisplan_id, \"type\", aantal) VALUES (?, ?, 1)", (plan_id, facility_type))
        con.commit()

        self.status_label.setText(f"{facility_type} gereserveerd voor plan.")
        QMessageBox.information(self, "Succes", f"{facility_type} gereserveerd!")

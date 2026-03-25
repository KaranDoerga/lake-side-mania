from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt

# Database access (kept local so start screen can show simple stats)
try:
    from db.database_functions import Database
except Exception:
    Database = None


class Startscherm(QWidget):
    """Mobile-style start screen with two large buttons:
    - Plan route -> opens scherm2
    - Instellingen -> opens scherm1 (settings)
    """
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        layout = QVBoxLayout()
        layout.setSpacing(20)

        # Top welcome label
        lbl = QLabel("Welkom bij Lake Side Mania!")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(lbl)

        # Show a small data summary (counts) if the DB is available
        stats_label = QLabel(self._load_stats_text())
        stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stats_label.setStyleSheet("font-size:13px; color:dimgray;")
        layout.addWidget(stats_label)

        # Add stretch to center the buttons on a mobile-like screen
        layout.addStretch(1)

        # Plan route button (primary)
        btn_plan = QPushButton("Plan route")
        btn_plan.setMinimumHeight(64)
        btn_plan.setStyleSheet("font-size:16px; padding:12px;")
        btn_plan.clicked.connect(self.open_plan_route)
        layout.addWidget(btn_plan)

        # Settings button (secondary)
        btn_settings = QPushButton("Instellingen")
        btn_settings.setMinimumHeight(56)
        btn_settings.setStyleSheet("font-size:15px; padding:10px;")
        btn_settings.clicked.connect(self.open_settings)
        layout.addWidget(btn_settings)

        layout.addStretch(2)

        # Small footer/help label
        footer = QLabel("Tik een knop om verder te gaan")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("font-size:12px; color:gray;")
        layout.addWidget(footer)

        self.setLayout(layout)

    def open_plan_route(self):
        # Navigate to scherm2 as the route planning page
        self.main_window.toon_pagina(self.main_window.scherm2)

    def open_settings(self):
        # Navigate to scherm1 which we repurpose as settings
        self.main_window.toon_pagina(self.main_window.scherm1)

    def _load_stats_text(self) -> str:
        if Database is None:
            return "(Geen lokale data beschikbaar)"

        try:
            db = Database()
            con = db.connection()
            cur = con.cursor()
            cur.execute("SELECT COUNT(*) FROM attractie")
            a_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM trein")
            t_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM reisplan")
            r_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM nieuws")
            n_count = cur.fetchone()[0]
            db.close()

            return f"Attracties: {a_count} · Treinen: {t_count} · Reisplannen: {r_count} · Nieuws: {n_count}"
        except Exception:
            return "(Data niet beschikbaar)"

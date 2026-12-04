from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt

# Database toegang (lokaal gehouden zodat startscherm eenvoudige statistieken kan tonen)
try:
    from db.database_functions import Database
except Exception:
    Database = None


class Startscherm(QWidget):
    """Mobiele-stijl startscherm met twee grote knoppen:
    - Reisplan samenstellen -> opent scherm2
    - Mijn LSM -> opent scherm1 (instellingen)
    """
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        layout = QVBoxLayout()
        layout.setSpacing(20)

        # Bovenste welkomstlabel
        lbl = QLabel("Welkom bij Lake Side Mania!")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(lbl)

        # Toon een kleine data samenvatting (aantallen) indien DB beschikbaar
        self.stats_label = QLabel(self._load_stats_text())
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stats_label.setStyleSheet("font-size:13px; color:dimgray;")
        layout.addWidget(self.stats_label)

        # Voeg stretch toe om knoppen te centreren op mobiel
        layout.addStretch(1)

        # Knoppen  layout
        from PyQt6.QtWidgets import QGridLayout
        button_layout = QGridLayout()
        
        btn_plan = QPushButton("Reisplan samenstellen")
        btn_plan.setMinimumHeight(56)
        btn_plan.setStyleSheet("font-size:15px; padding:10px;")
        btn_plan.clicked.connect(self.open_plan_route)
        button_layout.addWidget(btn_plan, 0, 0)

        btn_checkin = QPushButton("Inchecken")
        btn_checkin.setMinimumHeight(56)
        btn_checkin.setStyleSheet("font-size:15px; padding:10px;")
        btn_checkin.clicked.connect(self.open_checkin)
        button_layout.addWidget(btn_checkin, 0, 1)

        btn_checkout = QPushButton("Uitchecken & feedback")
        btn_checkout.setMinimumHeight(56)
        btn_checkout.setStyleSheet("font-size:15px; padding:10px;")
        btn_checkout.clicked.connect(self.open_checkout)
        button_layout.addWidget(btn_checkout, 1, 0)

        btn_mijnlsm = QPushButton("Mijn LSM")
        btn_mijnlsm.setMinimumHeight(56)
        btn_mijnlsm.setStyleSheet("font-size:15px; padding:10px;")
        btn_mijnlsm.clicked.connect(self.open_mijnlsm)
        button_layout.addWidget(btn_mijnlsm, 1, 1)

        btn_map = QPushButton("Plattegrond")
        btn_map.setMinimumHeight(56)
        btn_map.setStyleSheet("font-size:15px; padding:10px;")
        btn_map.clicked.connect(self.open_map)
        button_layout.addWidget(btn_map, 2, 0)

        btn_operator = QPushButton("Operator overzicht")
        btn_operator.setMinimumHeight(56)
        btn_operator.setStyleSheet("font-size:15px; padding:10px;")
        btn_operator.clicked.connect(self.open_operator)
        button_layout.addWidget(btn_operator, 2, 1)

        layout.addLayout(button_layout)

        layout.addStretch(2)

        # Small footer/help label
        footer = QLabel("Tik een knop om verder te gaan")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("font-size:12px; color:gray;")
        layout.addWidget(footer)

        self.setLayout(layout)

    def open_plan_route(self):
        # Navigate naar travel plan 
        self.main_window.toon_pagina(self.main_window.scherm2)

    def open_checkin(self):
        # Navigate naar check-in 
        self.main_window.toon_pagina(self.main_window.scherm3)

    def open_checkout(self):
        # Navigate naar checkout & feedback 
        self.main_window.toon_pagina(self.main_window.scherm4)

    def open_mijnlsm(self):
        # Navigate naar Mijn LSM screen
        self.main_window.toon_pagina(self.main_window.scherm1)

    def open_map(self):
        # Navigate naar map screen
        self.main_window.toon_pagina(self.main_window.scherm5)

    def open_operator(self):
        # Navigate naar operator overzicht screen
        self.main_window.toon_pagina(self.main_window.scherm6)

    def refresh(self):
        # Refresh statistics 
        self.stats_label.setText(self._load_stats_text())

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

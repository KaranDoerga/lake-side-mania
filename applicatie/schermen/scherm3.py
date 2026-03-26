from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox, QHBoxLayout, QMessageBox
from PyQt6.QtCore import Qt
from .nav_menu import NavMenu
from db.database_functions import Database

class Scherm3(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()
        self.shuttle_train_id = 1  # Assuming the shuttle is train 1

        layout = QVBoxLayout()

        # Titel
        title = QLabel("Inchecken met reisplan")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(title)

        # Plan selectie
        plan_layout = QHBoxLayout()
        plan_layout.addWidget(QLabel("Selecteer reisplan:"))
        self.plan_combo = QComboBox()
        self.load_plans()
        plan_layout.addWidget(self.plan_combo)
        layout.addLayout(plan_layout)

        # Incheckknop
        self.checkin_btn = QPushButton("Inchecken met geselecteerd reisplan")
        self.checkin_btn.clicked.connect(self.check_in)
        layout.addWidget(self.checkin_btn)

        # Bezoekersaantallen sectie
        layout.addWidget(QLabel("Bezoekers per attractie (van ingecheckte plannen):"))
        self.visitors_layout = QVBoxLayout()
        self.update_visitor_counts()
        layout.addLayout(self.visitors_layout)

        layout.addStretch(1)

        # Voeg onderste navigatiemenu toe
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

    def load_plans(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam FROM reisplan")
        plans = cur.fetchall()
        self.plan_combo.clear()
        self.plan_combo.addItem("<Selecteer reisplan>", None)

        selected_plan_id = None
        # Kies plan met huidige trein indien beschikbaar (één plan per trein verwacht)
        cur.execute("SELECT id FROM reisplan WHERE ingecheckt_trein_id = ?", (self.shuttle_train_id,))
        current_plan = cur.fetchone()
        if current_plan:
            selected_plan_id = current_plan[0]

        for plan_id, name in plans:
            self.plan_combo.addItem(name, plan_id)

        # Zorg ervoor dat het ingecheckte plan voorgeselecteerd is wanneer we er een hebben
        if selected_plan_id is not None:
            index = self.plan_combo.findData(selected_plan_id)
            if index != -1:
                self.plan_combo.setCurrentIndex(index)

    def refresh(self):
        self.load_plans()
        self.update_visitor_counts()

    def check_in(self):
        plan_id = self.plan_combo.currentData()
        if plan_id is None:
            QMessageBox.warning(self, "Fout", "Selecteer eerst een plan voordat je incheckt.")
            return
        
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("UPDATE reisplan SET ingecheckt_trein_id = ? WHERE id = ?", (self.shuttle_train_id, plan_id))
        con.commit()
        
        QMessageBox.information(self, "Succes", "Ingecheckt! De shuttle volgt nu uw reisplan.")
        self.refresh()
        # Stel het gekozen plan in als geselecteerd, indien gevonden
        index = self.plan_combo.findData(plan_id)
        if index != -1:
            self.plan_combo.setCurrentIndex(index)

    def update_visitor_counts(self):
        # Wis bestaande
        for i in reversed(range(self.visitors_layout.count())):
            widget = self.visitors_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        con = self.db.connection()
        cur = con.cursor()
        
        # Pak attracties met hoevele ingecheckte plannen deze attractie bevatten
        cur.execute("""
            SELECT a.naam, COUNT(DISTINCT ra.reisplan_id) as visitors
            FROM attractie a
            JOIN reisplan_attractie ra ON a.id = ra.attractie_id
            JOIN reisplan r ON ra.reisplan_id = r.id
            WHERE r.ingecheckt_trein_id IS NOT NULL
            GROUP BY a.id, a.naam
            ORDER BY visitors DESC
        """)
        
        counts = cur.fetchall()
        if not counts:
            self.visitors_layout.addWidget(QLabel("Nog geen ingecheckte plannen."))
        else:
            for name, visitors in counts:
                label = QLabel(f"{name}: {visitors} bezoeker(s)")
                self.visitors_layout.addWidget(label)

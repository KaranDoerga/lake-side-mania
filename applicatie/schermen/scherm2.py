from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QLineEdit, QListWidget, QHBoxLayout, QCheckBox, QMessageBox, QComboBox, QScrollArea, QFrame
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage
from .nav_menu import NavMenu
from db.database_functions import Database
import qrcode
from io import BytesIO
from datetime import date
from PIL import Image
import sqlite3

class Scherm2(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()
        self.current_plan_id = None
        self.attractions = []  # List of (id, name)
        self.selected_attractions = set()
        self.load_attractions()

        layout = QVBoxLayout()

        # Titel
        title = QLabel("Reisplan samenstellen")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(title)

        # Plan selectie
        plan_layout = QHBoxLayout()
        plan_layout.addWidget(QLabel("Selecteer of maak nieuw plan:"))
        self.plan_combo = QComboBox()
        self.plan_combo.addItem("Nieuw plan", None)
        self.load_existing_plans()
        self.plan_combo.currentIndexChanged.connect(self.on_plan_selected)
        plan_layout.addWidget(self.plan_combo)
        layout.addLayout(plan_layout)

        # Plan naam invoer
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Naam van het plan:"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Voer een unieke naam in")
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)

        # Attracties sectie
        layout.addWidget(QLabel("Selecteer attracties:"))
        
        # Scroll gebied voor attracties
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(200)
        attractions_widget = QWidget()
        self.attractions_layout = QVBoxLayout(attractions_widget)
        self.load_attraction_checkboxes()
        scroll.setWidget(attractions_widget)
        layout.addWidget(scroll)

        # Knoppen
        buttons_layout = QHBoxLayout()
        self.save_btn = QPushButton("Opslaan")
        self.save_btn.clicked.connect(self.save_plan)
        buttons_layout.addWidget(self.save_btn)
        
        self.qr_btn = QPushButton("Genereer QR-code")
        self.qr_btn.clicked.connect(self.generate_qr)
        self.qr_btn.setEnabled(False)
        buttons_layout.addWidget(self.qr_btn)
        
        layout.addLayout(buttons_layout)

        # Direct naar inchecken
        btn_checkin = QPushButton("Ga naar inchecken")
        btn_checkin.clicked.connect(lambda: self.main_window.toon_pagina(self.main_window.scherm3))
        layout.addWidget(btn_checkin)

        # Bekijk plattegrond
        btn_map = QPushButton("Bekijk plattegrond")
        btn_map.clicked.connect(lambda: self.main_window.toon_pagina(self.main_window.scherm5))
        layout.addWidget(btn_map)

        # QR weergave
        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.qr_label)

        # Duw nav naar de bodem
        layout.addStretch(1)

        # Voeg onderste navigatiemenu toe
        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

    def refresh(self):
        self.load_attractions()
        self.load_attraction_checkboxes()
        self.load_existing_plans()

    def load_attractions(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam FROM attractie")
        self.attractions = cur.fetchall()

    def load_existing_plans(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam FROM reisplan")
        plans = cur.fetchall()
        self.plan_combo.clear()
        self.plan_combo.addItem("Nieuw plan", None)
        for plan_id, name in plans:
            self.plan_combo.addItem(name, plan_id)

    def on_plan_selected(self):
        plan_id = self.plan_combo.currentData()
        if plan_id is None:
            # New plan
            self.current_plan_id = None
            self.name_input.clear()
            self.selected_attractions.clear()
            self.update_checkboxes()
            self.qr_btn.setEnabled(False)
            self.qr_label.clear()
        else:
            # Laad  plan
            self.current_plan_id = plan_id
            self.load_plan(plan_id)

    def load_plan(self, plan_id):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT naam FROM reisplan WHERE id = ?", (plan_id,))
        name = cur.fetchone()[0]
        self.name_input.setText(name)
        
        cur.execute("SELECT attractie_id FROM reisplan_attractie WHERE reisplan_id = ?", (plan_id,))
        self.selected_attractions = set(row[0] for row in cur.fetchall())
        self.update_checkboxes()
        self.qr_btn.setEnabled(True)

    def load_attraction_checkboxes(self):
        # Clear attractie
        for i in reversed(range(self.attractions_layout.count())):
            widget = self.attractions_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        self.checkboxes = {}
        for attr_id, name in self.attractions:
            cb = QCheckBox(name)
            cb.setChecked(attr_id in self.selected_attractions)
            cb.stateChanged.connect(lambda state, aid=attr_id: self.on_attraction_toggled(aid, state))
            self.attractions_layout.addWidget(cb)
            self.checkboxes[attr_id] = cb

    def update_checkboxes(self):
        for attr_id, cb in self.checkboxes.items():
            cb.setChecked(attr_id in self.selected_attractions)

    def on_attraction_toggled(self, attr_id, state):
        if state == Qt.CheckState.Checked.value:
            self.selected_attractions.add(attr_id)
        else:
            self.selected_attractions.discard(attr_id)

    def save_plan(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Fout", "Voer een naam in voor het plan.")
            return
        
        con = self.db.connection()
        cur = con.cursor()
        
        try:
            if self.current_plan_id is None:
                # New plan
                today = date.today().isoformat()
                cur.execute("INSERT INTO reisplan (naam, geldig_op) VALUES (?, ?)", (name, today))
                self.current_plan_id = cur.lastrowid
                self.plan_combo.addItem(name, self.current_plan_id)
                self.plan_combo.setCurrentText(name)
            else:
                # Update Plan
                cur.execute("UPDATE reisplan SET naam = ? WHERE id = ?", (name, self.current_plan_id))
            
            # Update attracties
            cur.execute("DELETE FROM reisplan_attractie WHERE reisplan_id = ?", (self.current_plan_id,))
            for attr_id in self.selected_attractions:
                cur.execute("INSERT INTO reisplan_attractie (reisplan_id, attractie_id) VALUES (?, ?)", (self.current_plan_id, attr_id))
            
            con.commit()
            QMessageBox.information(self, "Succes", "Reisplan opgeslagen!")
            self.qr_btn.setEnabled(True)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Fout", "Deze naam bestaat al. Kies een unieke naam.")
        finally:
            pass  # Niet db sluiten

    def generate_qr(self):
        if self.current_plan_id is None:
            return
        
        # Maak QR
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT naam, geldig_op FROM reisplan WHERE id = ?", (self.current_plan_id,))
        name, valid_date = cur.fetchone()
        
        qr_data = f"Plan: {name}\nID: {self.current_plan_id}\nGeldig: {valid_date}"
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill='black', back_color='white')
        
        # Convert to QPixmap
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        image = QImage()
        image.loadFromData(buffer.getvalue())
        pixmap = QPixmap.fromImage(image)
        
        self.qr_label.setPixmap(pixmap.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio))

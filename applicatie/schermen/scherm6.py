from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox,
    QHBoxLayout, QMessageBox, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt, QTimer
from .nav_menu import NavMenu
from db.database_functions import Database


class SchermOperator(QWidget):
    """Operator inzicht scherm (US3):
    Als operator wil ik inzicht hebben in het totale reisplan van de shuttlebus zodat ik weet welke
    attracties worden aangedaan.
    AC1: Per attractie zie ik het aantal bezoekers; alleen attracties met >= 1 bezoekers worden getoond.
    AC2: Ik kan de huidige shuttlebuslocatie instellen (gesimuleerd, via een knop), wat wordt opgeslagen.
    AC3: Ik kan alle bezoekers bij de huidige attractie tegelijk uitchecken; hun plan wordt uitgecheckt (niet
    verwijderd) en de huidige attractie wordt uit het plan verwijderd
    """

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.db = Database()

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Titel
        title = QLabel("Operator – Overzicht")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:600;")
        layout.addWidget(title)

        # --- AC1: Bezoekers per attractie ---
        layout.addWidget(QLabel("Bezoekers per attractie (ingecheckt):"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(150)
        self.visitors_widget = QWidget()
        self.visitors_layout = QVBoxLayout(self.visitors_widget)
        self.visitors_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.visitors_widget)
        layout.addWidget(scroll)

        # --- AC2: Huidige locatie instellen ---
        loc_frame = QFrame()
        loc_frame.setFrameStyle(QFrame.Shape.Box)
        loc_layout = QVBoxLayout()
        loc_layout.setSpacing(6)

        loc_layout.addWidget(QLabel("Stel huidige shuttlebuslocatie in:"))
        loc_row = QHBoxLayout()
        self.location_combo = QComboBox()
        self.load_attractions()
        loc_row.addWidget(self.location_combo, 1)

        self.set_location_btn = QPushButton("Sla op")
        self.set_location_btn.setFixedWidth(70)
        self.set_location_btn.clicked.connect(self.save_location)
        loc_row.addWidget(self.set_location_btn)
        loc_layout.addLayout(loc_row)

        self.current_location_label = QLabel("Huidige locatie: (laden...)")
        self.current_location_label.setStyleSheet("color: dimgray; font-size: 12px;")
        loc_layout.addWidget(self.current_location_label)

        loc_frame.setLayout(loc_layout)
        layout.addWidget(loc_frame)

        # --- AC3: Iedereen uitchecken bij huidige attractie ---
        checkout_frame = QFrame()
        checkout_frame.setFrameStyle(QFrame.Shape.Box)
        checkout_layout = QVBoxLayout()
        checkout_layout.setSpacing(6)

        huidige_row = QHBoxLayout()
        huidige_row.addWidget(QLabel("Huidige attractie:"))
        self.huidige_attractie_label = QLabel("(niet ingesteld)")
        self.huidige_attractie_label.setStyleSheet("font-weight: 600;")
        huidige_row.addWidget(self.huidige_attractie_label, 1)
        checkout_layout.addLayout(huidige_row)

        self.checkout_all_btn = QPushButton("Iedereen uitchecken bij huidige attractie")
        self.checkout_all_btn.clicked.connect(self.checkout_all_at_current)
        checkout_layout.addWidget(self.checkout_all_btn)

        self.checkout_status = QLabel("")
        self.checkout_status.setWordWrap(True)
        self.checkout_status.setStyleSheet("color: green;")
        checkout_layout.addWidget(self.checkout_status)

        checkout_frame.setLayout(checkout_layout)
        layout.addWidget(checkout_frame)

        layout.addStretch(1)

        nav = NavMenu(self.main_window)
        layout.addWidget(nav)

        self.setLayout(layout)

        self.update_visitors()
        self.update_current_location()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(5000)

    def refresh(self):
        self.update_visitors()
        self.update_current_location()

    def load_attractions(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("SELECT id, naam FROM attractie ORDER BY naam")
        self.location_combo.clear()
        for attr_id, naam in cur.fetchall():
            self.location_combo.addItem(naam, attr_id)

    def update_visitors(self):
        for i in reversed(range(self.visitors_layout.count())):
            w = self.visitors_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        con = self.db.connection()
        cur = con.cursor()
        cur.execute("""
            SELECT a.naam, COUNT(DISTINCT ra.reisplan_id) AS bezoekers
            FROM attractie a
            JOIN reisplan_attractie ra ON a.id = ra.attractie_id
            JOIN reisplan r ON ra.reisplan_id = r.id
            WHERE r.ingecheckt_trein_id IS NOT NULL
            GROUP BY a.id, a.naam
            HAVING bezoekers >= 1
            ORDER BY bezoekers DESC
        """)
        rows = cur.fetchall()

        if not rows:
            self.visitors_layout.addWidget(QLabel("Geen ingecheckte bezoekers."))
        else:
            for naam, bezoekers in rows:
                self.visitors_layout.addWidget(
                    QLabel(f"• {naam}: {bezoekers} bezoeker(s)")
                )

    def update_current_location(self):
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("""
            SELECT a.id, a.naam FROM trein t
            LEFT JOIN attractie a ON a.id = t.huidige_attractie_id
            WHERE t.id = 1
        """)
        row = cur.fetchone()
        if row and row[1]:
            self.huidige_attractie_label.setText(row[1])
            self.current_location_label.setText(f"Huidige locatie: {row[1]}")
            index = self.location_combo.findData(row[0])
            if index != -1:
                self.location_combo.setCurrentIndex(index)
        else:
            self.huidige_attractie_label.setText("(niet ingesteld)")
            self.current_location_label.setText("Huidige locatie: (niet ingesteld)")

    def save_location(self):
        attr_id = self.location_combo.currentData()
        if attr_id is None:
            return
        con = self.db.connection()
        cur = con.cursor()
        cur.execute("UPDATE trein SET huidige_attractie_id = ? WHERE id = 1", (attr_id,))
        con.commit()
        self.checkout_status.setText("")
        self.update_current_location()
        naam = self.location_combo.currentText()
        QMessageBox.information(self, "Opgeslagen", f"Shuttlebuslocatie ingesteld op:\n{naam}")

    def checkout_all_at_current(self):
        con = self.db.connection()
        cur = con.cursor()

        cur.execute("SELECT huidige_attractie_id FROM trein WHERE id = 1")
        row = cur.fetchone()
        if not row or row[0] is None:
            QMessageBox.warning(self, "Fout", "Er is geen huidige attractie ingesteld voor de shuttle.")
            return

        huidige_id = row[0]

        cur.execute("SELECT naam FROM attractie WHERE id = ?", (huidige_id,))
        naam_row = cur.fetchone()
        naam = naam_row[0] if naam_row else str(huidige_id)

        cur.execute("""
            SELECT r.id FROM reisplan r
            JOIN reisplan_attractie ra ON r.id = ra.reisplan_id
            WHERE r.ingecheckt_trein_id IS NOT NULL
              AND ra.attractie_id = ?
        """, (huidige_id,))
        plan_ids = [r[0] for r in cur.fetchall()]

        if not plan_ids:
            QMessageBox.information(self, "Info", f"Geen ingecheckte bezoekers bij {naam}.")
            return

        for plan_id in plan_ids:
            cur.execute(
                "UPDATE reisplan SET ingecheckt_trein_id = NULL WHERE id = ?",
                (plan_id,),
            )
            cur.execute(
                "DELETE FROM reisplan_attractie WHERE reisplan_id = ? AND attractie_id = ?",
                (plan_id, huidige_id),
            )

        con.commit()

        self.checkout_status.setText(f"{len(plan_ids)} bezoeker(s) uitgecheckt bij {naam}.")
        self.update_visitors()
        self.update_current_location()
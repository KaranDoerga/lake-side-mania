# =============================================================
# main.py — Startpunt van de LSM Operator Interface
# =============================================================
# Start de applicatie met: python main.py
#
# Benodigde packages:
#   pip install PyQt6 paho-mqtt mysql-connector-python
# =============================================================

import sys
from PyQt6.QtWidgets import QApplication
from software.gui import HMIVenster


def main():
    app = QApplication(sys.argv)

    # Optioneel: stel de applicatie-stijl in
    app.setStyle("Fusion")

    venster = HMIVenster()
    venster.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

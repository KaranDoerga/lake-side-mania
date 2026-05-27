"""
kpi_template.py – Lege template voor een nieuwe KPI.

Kopieer dit bestand en hernoem het naar kpi1.py, kpi3.py, etc.
Vul kaart_waarde() en build_detail() in met jouw eigen logica.

Importeer jouw data vanuit data.py:
    from data import df_trein_valid, df_shuttle
"""

import tkinter as tk
from data import df_trein_valid, df_shuttle

BG    = "#F4F6FA"
WIT   = "#FFFFFF"
GRIJS = "#888888"
TEKST = "#1A1A2E"


def kaart_waarde():
    """
    Geeft (waarde_tekst, eenheid) terug voor de hoofdkaart.
    Voorbeeld: return "8.2", "/10"
    """
    return "—", ""


def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    """
    Bouwt het detailscherm in het gegeven frame.
    Vul hier jouw grafieken en statistieken in.
    """
    for w in ouder.winfo_children():
        w.destroy()

    tk.Label(
        ouder,
        text="Nog niet ingevuld – voeg hier jouw KPI-visualisatie toe.",
        font=("Helvetica", 12),
        bg=BG, fg=GRIJS,
    ).pack(expand=True)

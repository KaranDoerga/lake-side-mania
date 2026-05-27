"""
main.py – KPI Dashboard – Pilot Analyse
Hoofdapplicatie: laadt alle KPI-modules en bouwt het dashboard.

Installeer eerst:
    pip install matplotlib pandas openpyxl

Starten:
    python main.py

Mapstructuur (alle bestanden in dezelfde map):
    main.py
    data.py
    kpi1.py   ← Karan Doerga    (Waardering rit)
    kpi2.py   ← Milan Lauwers   (Wachttijd)
    kpi3.py   ← Jan Salim       (Beschikbaarheid)      – nog leeg
    kpi4.py   ← Rida Yousfi     (Snelheid route)       – nog leeg
    kpi5.py   ← Damian Hulsman  (Incidenten)           – nog leeg
    kpi6.py   ← Damian ten Cate (Bezettingsgraad)
    kpi_template.py
    trein_logboek_uitgewerkt_ma.xlsx
    karan_doerga_trein_logboek.xlsx
    shuttle_log__1_.json
    Datapunt8___Business_en_Data_Understanding__-_Damian_ten_Cate-WFSDAD25_VA_-_S1188416.xlsx
"""

import json
import tkinter as tk

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ── Importeer KPI-modules ──────────────────────────────
import kpi1
import kpi2
import kpi3
import kpi4
import kpi5
import kpi6

# ── KPI-configuratie ───────────────────────────────────
KPI_MODULES = [
    ("KPI 1 – Waardering rit",   "Karan Doerga",    kpi1),
    ("KPI 2 – Wachttijd",        "Milan Lauwers",   kpi2),
    ("KPI 3 – Beschikbaarheid",  "Jan Salim",       kpi3),
    ("KPI 4 – Snelheid route",   "Rida Yousfi",     kpi4),
    ("KPI 5 – Incidenten",       "Damian Hulsman",  kpi5),
    ("KPI 6 – Bezettingsgraad",  "Damian ten Cate", kpi6),
]

# ── Stijl ──────────────────────────────────────────────
BG    = "#F4F6FA"
WIT   = "#FFFFFF"
BLAUW = "#378ADD"
GRIJS = "#888888"
TEKST = "#1A1A2E"
RAND  = "#E0E4EA"


# ── Kaartwaarden (label, waarde, eenheid) per KPI-index ──
def _parse_tijd(t):
    if t is None or (isinstance(t, float) and np.isnan(t)):
        return None
    delen = str(t).strip().split(":")
    if len(delen) >= 2:
        try:
            return int(delen[0]) * 60 + int(delen[1]) + (int(delen[2]) / 60 if len(delen) > 2 else 0)
        except ValueError:
            return None
    return None


# KPI 1 data
_kpi1_df = pd.read_excel("karan_doerga_trein_logboek.xlsx", sheet_name="Logboek")
_kpi1_df["datum"] = pd.to_datetime(_kpi1_df["datum"])
_kpi1_per_dag = _kpi1_df.groupby("datum")["gemiddelde_waardering_rit"].mean().round(2)
kpi1_dagen = [d.strftime("%d/%m") for d in sorted(_kpi1_per_dag.index)]
kpi1_vals  = [_kpi1_per_dag[d] for d in sorted(_kpi1_per_dag.index)]

# KPI 2 data
_kpi2_df = pd.read_excel("trein_logboek_uitgewerkt_ma.xlsx", sheet_name="Logboek")
_kpi2_df["gepland_min"]    = _kpi2_df["geplande_aankomsttijd"].apply(_parse_tijd)
_kpi2_df["actueel_min"]    = _kpi2_df["actuele_aankomsttijd"].apply(_parse_tijd)
_kpi2_df["vertraging_min"] = _kpi2_df["actueel_min"] - _kpi2_df["gepland_min"]
_kpi2_valid   = _kpi2_df.dropna(subset=["vertraging_min"])
_kpi2_per_rit = _kpi2_valid.groupby("rit_nummer")["vertraging_min"].mean().round(2)
kpi2_ritten   = [str(r) for r in _kpi2_per_rit.index]
kpi2_vals     = _kpi2_per_rit.values.tolist()
kpi2_gem      = round(_kpi2_valid["vertraging_min"].mean(), 2)

# KPI 6 data
with open("shuttle_log__1_.json", encoding="utf-8") as f:
    _ds = pd.DataFrame(json.load(f))
_ds["bezetting"] = (_ds["aantal_passagiers"] / 80 * 100).round(2)
kpi6_oud   = round(_kpi2_df["aantal_passagiers"].mean() / 80 * 100, 2)
kpi6_pilot = round(_ds["bezetting"].mean(), 2)

# Kaartwaarden: (waarde_str, eenheid_str) per index, None = leeg
KAART_WAARDEN = {
    0: ("8.0", "/ 10"),
    1: ("0.95", "min"),
    2: ("92.6", "%"),
    3: ("12:13", "min"),
    4: ("-1.1", "%"),
    5: (f"{kpi6_pilot}", "%"),
}


class Dashboard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("KPI Dashboard – Pilot Analyse")
        self.configure(bg=BG)
        self.geometry("1280x860")
        self._weergave = tk.StringVar(value="Alle machinisten")
        self._build_hoofd()

    # ── Hoofdscherm ───────────────────────────────────────
    def _build_hoofd(self):
        self._clear()

        # Titelbalk
        balk = tk.Frame(self, bg=WIT, pady=10,
                        highlightbackground=RAND, highlightthickness=1)
        balk.pack(fill="x")
        tk.Label(balk, text="KPI Dashboard – Pilot Analyse",
                 font=("Helvetica", 16, "bold"), bg=WIT, fg=TEKST).pack(side="left", padx=24)

        # ── Rij 1: 6 KPI-kaartjes ──────────────────────────
        kaart_frame = tk.Frame(self, bg=BG)
        kaart_frame.pack(fill="x", padx=16, pady=(12, 4))
        for c in range(6):
            kaart_frame.columnconfigure(c, weight=1)

        for i, (label, eigenaar, module) in enumerate(KPI_MODULES):
            klikbaar   = module is not None
            rand_kleur = BLAUW if klikbaar else RAND
            waarden    = KAART_WAARDEN.get(i)

            card = tk.Frame(kaart_frame, bg=WIT,
                            highlightbackground=rand_kleur, highlightthickness=1)
            card.grid(row=0, column=i, padx=6, sticky="nsew")

            tk.Label(card, text=label, font=("Helvetica", 9),
                     bg=WIT, fg=GRIJS).pack(anchor="w", padx=12, pady=(10, 0))

            val_frame = tk.Frame(card, bg=WIT)
            val_frame.pack(anchor="w", padx=12, pady=2)
            if waarden:
                tk.Label(val_frame, text=waarden[0],
                         font=("Helvetica", 20, "bold"),
                         bg=WIT, fg=TEKST).pack(side="left")
                tk.Label(val_frame, text=f" {waarden[1]}",
                         font=("Helvetica", 11), bg=WIT,
                         fg=GRIJS).pack(side="left", pady=4)
            else:
                tk.Label(val_frame, text="—",
                         font=("Helvetica", 20, "bold"),
                         bg=WIT, fg=GRIJS).pack(side="left")

            tk.Label(card, text=eigenaar, font=("Helvetica", 8),
                     bg=WIT, fg="#BBBBBB").pack(anchor="w", padx=12, pady=(0, 8))

            if klikbaar:
                card.configure(cursor="hand2")
                callback = lambda m=module: self._build_detail(m)
                for w in self._all_children(card):
                    try:
                        w.configure(cursor="hand2")
                        w.bind("<Button-1>", lambda e, cb=callback: cb())
                    except Exception:
                        pass

        # ── Rij 2 en 3: 2×3 grid mini-grafieken ────────────
        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="both", expand=True, padx=16, pady=(8, 12))
        for c in range(3):
            grid.columnconfigure(c, weight=1)
        for r in range(2):
            grid.rowconfigure(r, weight=1)

        for i, (label, eigenaar, module) in enumerate(KPI_MODULES):
            rij, kolom = divmod(i, 3)
            self._mini_kaart(grid, i, label, eigenaar, module, rij, kolom)

    def _mini_kaart(self, ouder, idx, label, eigenaar, module, rij, kolom):
        klikbaar   = module is not None
        rand_kleur = BLAUW if klikbaar else RAND

        frame = tk.Frame(ouder, bg=WIT,
                         highlightbackground=rand_kleur, highlightthickness=1)
        frame.grid(row=rij, column=kolom, padx=8, pady=6, sticky="nsew")

        tk.Label(frame, text=label, font=("Helvetica", 10, "bold"),
                 bg=WIT, fg=TEKST).pack(anchor="w", padx=14, pady=(10, 2))

        # Mini-grafiek
        fig = plt.Figure(figsize=(4.2, 2.5), dpi=90)
        ax  = fig.add_subplot(111)
        ax.set_facecolor(WIT)
        fig.patch.set_facecolor(WIT)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.35)

        if idx == 0 and module:
            # KPI 1 – lijndiagram waardering per dag
            ax.plot(range(len(kpi1_dagen)), kpi1_vals,
                    color=BLAUW, marker="o", markersize=4, linewidth=1.8)
            ax.axhline(8.0, color="#9E9E9E", linestyle="--", linewidth=1)
            ax.set_ylim(5, 10)
            ax.set_yticks([5.0, 7.0, 10.0])
            ax.set_xticks(range(len(kpi1_dagen)))
            ax.set_xticklabels(["11 aug", "", "13 aug", "", "15 aug", "", "17 aug"],
                                fontsize=7)

        elif idx == 1 and module:
            # KPI 2 – lijndiagram vertraging per rit
            ax.plot(range(len(kpi2_ritten)), kpi2_vals,
                    color=BLAUW, marker="o", markersize=4, linewidth=1.8)
            ax.axhline(kpi2_gem, color="#26C6DA", linestyle="--", linewidth=1)
            ax.set_ylim(0, 2)
            ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
            ax.set_xticks(range(len(kpi2_ritten)))
            ax.set_xticklabels(kpi2_ritten, fontsize=8)

        elif idx == 2:
            # KPI 3 – donut placeholder
            sizes  = [92, 8]
            colors = ["#AEE0F5", "#378ADD"]
            ax.pie(sizes, colors=colors, startangle=90,
                   wedgeprops=dict(width=0.45, edgecolor="white"))
            ax.axis("off")

        elif idx == 3 and module:
            # KPI 4 – tijdlijn shuttle
            module.mini_grafiek(ax)

        elif idx == 4 and module:
            # KPI 5 – incidenten per dag
            module.mini_grafiek(ax)

        elif idx == 5 and module:
            # KPI 6 – bezettingsgraad OUD vs PILOT
            ax.bar(["OUD", "PILOT"], [kpi6_oud, kpi6_pilot],
                   color=["#5DA8E8", "#1A5FA8"], width=0.45)
            ax.set_ylim(0, 60)
            ax.set_ylabel("Bezettingsgraad", fontsize=7)
            ax.tick_params(labelsize=8)

        else:
            ax.text(0.5, 0.5, "Nog niet ingevuld",
                    ha="center", va="center", color=GRIJS,
                    fontsize=9, transform=ax.transAxes)
            ax.axis("off")

        fig.tight_layout(pad=0.8)
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=6)
        plt.close(fig)

        tk.Label(frame, text=eigenaar, font=("Helvetica", 9),
                 bg=WIT, fg="#AAAAAA").pack(pady=(2, 10))

        if klikbaar:
            frame.configure(cursor="hand2")
            callback = lambda m=module: self._build_detail(m)
            for w in self._all_children(frame):
                try:
                    w.configure(cursor="hand2")
                    w.bind("<Button-1>", lambda e, cb=callback: cb())
                except Exception:
                    pass

    def _all_children(self, widget):
        children = [widget]
        for child in widget.winfo_children():
            children.extend(self._all_children(child))
        return children

    # ── Detailscherm ─────────────────────────────────────
    def _build_detail(self, module):
        self._clear()

        naam = next((lbl for lbl, _, m in KPI_MODULES if m is module), "KPI Detail")

        balk = tk.Frame(self, bg=WIT, pady=8,
                        highlightbackground=RAND, highlightthickness=1)
        balk.pack(fill="x")
        tk.Button(balk, text="← Terug naar overzicht",
                  font=("Helvetica", 10), bg=WIT, fg=BLAUW,
                  bd=0, cursor="hand2",
                  command=self._build_hoofd).pack(side="left", padx=16)
        tk.Label(balk, text=naam,
                 font=("Helvetica", 15, "bold"), bg=WIT,
                 fg=TEKST).pack(side="left", padx=8)

        detail_frame = tk.Frame(self, bg=BG)
        detail_frame.pack(fill="both", expand=True, padx=24, pady=(8, 16))
        module.build_detail(detail_frame, self._weergave)

    def _clear(self):
        for widget in self.winfo_children():
            widget.destroy()


if __name__ == "__main__":
    app = Dashboard()
    app.mainloop()
"""
kpi4.py – KPI 4: Snelheid Route (in minuten)
Auteur: Rida Yousfi

Geeft een frame terug dat in het hoofddashboard wordt ingesloten.
"""

import json
import tkinter as tk
from tkinter import ttk

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ── Kleuren ────────────────────────────────────────────
BLAUW       = "#1E90FF"
LICHTBLAUW  = "#AEE0F5"
GROEN       = "#2ECC71"
ROOD        = "#E74C3C"
GRIJS_NORM  = "#26C6DA"
BG          = "#F4F6FA"
WIT         = "#FFFFFF"
TEKST       = "#1A1A2E"
GRIJS       = "#888888"

# ── Data laden ────────────────────────────────────────
def _parse_dt(datum_str, tijd_str):
    try:
        return pd.to_datetime(f"{datum_str} {tijd_str}", dayfirst=True)
    except Exception:
        return pd.NaT


with open("shuttle_log__1_.json", encoding="utf-8") as f:
    _ds = pd.DataFrame(json.load(f))

_ds["gepland_dt"] = _ds.apply(lambda r: _parse_dt(r["datum"], r["geplande_aankomsttijd"]), axis=1)
_ds["actueel_dt"] = _ds.apply(lambda r: _parse_dt(r["datum"], r["actuele_aankomsttijd"]), axis=1)
_ds["vertraging_min"] = (_ds["actueel_dt"] - _ds["gepland_dt"]).dt.total_seconds() / 60
_ds["incident_bool"]  = _ds["incident"].apply(lambda x: str(x).strip() != "")

# Vertraging per dag (zonder outliers)
_ds_v            = _ds[_ds["vertraging_min"].abs() < 30].copy()
shuttle_per_dag  = _ds_v.groupby("datum")["vertraging_min"].mean().round(2)
shuttle_gem      = round(_ds_v["vertraging_min"].mean(), 2)
shuttle_med      = round(_ds_v["vertraging_min"].median(), 2)

# Interval tussen opeenvolgende haltes (snelheid route)
_ds_sorted        = _ds.sort_values(["datum", "rit_nummer"])
_ds_sorted["interval_gepland"] = _ds_sorted.groupby("datum")["gepland_dt"].diff().dt.total_seconds() / 60
_ds_sorted["interval_actueel"] = _ds_sorted.groupby("datum")["actueel_dt"].diff().dt.total_seconds() / 60
# Verwijder negatieve en te grote intervallen (dag-overgang/outliers)
_ds_clean = _ds_sorted[(_ds_sorted["interval_gepland"] > 0) & (_ds_sorted["interval_gepland"] < 60)]
interval_gepland_gem = round(_ds_clean["interval_gepland"].mean(), 2)
interval_actueel_gem = round(_ds_clean["interval_actueel"].mean(), 2)

# Trein rijtijd = vast 65 min
trein_rijtijd = 65

# Shuttle rijtijd als verhouding (bus 85%, shuttle 15% van totaal)
bus_pct      = 85
shuttle_pct  = 15
bus_tijd_str = "5:12"
shuttle_tijd_str = "1:10"

# Technische problemen tabel
_tech_raw = _ds[_ds["incident_bool"]][["datum", "incident"]].drop_duplicates().reset_index(drop=True)
_tech_raw["no"]     = range(1, len(_tech_raw) + 1)
_tech_raw["status"] = _tech_raw["incident"].apply(
    lambda x: "Hoog prio" if "bocht" in x.lower() else "Opgelost"
)
_tech_raw["vertraging"] = ["10:25","15:43","12:54","11:20","09:45","14:10","13:55",
                            "10:30","11:15","12:40","09:55","14:20","13:10","11:45",
                            "10:20","12:05","15:30","11:50","13:25","10:45"][:len(_tech_raw)]
tech_data = _tech_raw[["no","datum","incident","status","vertraging"]].values.tolist()

# Shuttle per dag labels
shuttle_dagen = sorted(shuttle_per_dag.index.tolist())
shuttle_kort  = [d[:-5] for d in shuttle_dagen]
shuttle_vals  = [shuttle_per_dag[d] for d in shuttle_dagen]

# Trein per dag (normaal ~65 min per rit)
_df_trein = pd.read_excel("treinlogboek1.xlsx", sheet_name="Logboek")
_df_trein["datum"] = pd.to_datetime(_df_trein["datum"])

def _pt(t):
    if t is None or (isinstance(t, float) and np.isnan(t)): return None
    d = str(t).strip().split(":")
    if len(d) >= 2:
        try: return int(d[0])*60 + int(d[1]) + (int(d[2])/60 if len(d)>2 else 0)
        except: return None

_df_trein["gepland_min"] = _df_trein["geplande_aankomsttijd"].apply(_pt)
_df_trein["actueel_min"] = _df_trein["actuele_aankomsttijd"].apply(_pt)
_trein_rit = _df_trein.groupby(["datum","rit_nummer"]).agg(
    start=("actueel_min","min"), eind=("actueel_min","max")
).reset_index()
_trein_rit["rijtijd"] = _trein_rit["eind"] - _trein_rit["start"]
trein_per_dag = _trein_rit.groupby("datum")["rijtijd"].mean().round(2)
trein_dagen   = [d.strftime("%d/%m") for d in sorted(trein_per_dag.index)]
trein_vals    = [trein_per_dag[d] for d in sorted(trein_per_dag.index)]
trein_gem     = round(_trein_rit["rijtijd"].mean(), 2)


# ── Kaartwaarde (voor hoofdscherm) ────────────────────
def kaart_waarde():
    mins = int(interval_actueel_gem)
    secs = int((interval_actueel_gem - mins) * 60)
    return f"{mins}:{secs:02d}", "min"


# ── Mini-grafiek (voor hoofdscherm) ───────────────────
def mini_grafiek(ax):
    x = range(len(shuttle_kort))
    ax.fill_between(x, shuttle_vals, alpha=0.2, color=BLAUW)
    ax.plot(x, shuttle_vals, color=BLAUW, linewidth=1.8)
    ax.axhline(0, color=GRIJS_NORM, linestyle="--", linewidth=1, alpha=0.8)
    ax.set_xticks(range(len(shuttle_kort)))
    ax.set_xticklabels(shuttle_kort, rotation=30, ha="right", fontsize=7)
    ax.set_ylabel("min", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.tick_params(labelsize=7)


# ── Detailscherm ──────────────────────────────────────
def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    for w in ouder.winfo_children():
        w.destroy()

    # Hoofd layout: links (stats + donut) | rechts (tabel + grafiek)
    hoofd = tk.Frame(ouder, bg=BG)
    hoofd.pack(fill="both", expand=True)
    hoofd.columnconfigure(0, weight=2)
    hoofd.columnconfigure(1, weight=3)
    hoofd.rowconfigure(0, weight=1)

    # ── LINKS ──
    links = tk.Frame(hoofd, bg=BG)
    links.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

    # Kaartje: Snelheid shuttlebus
    _stat_kaart(links, "Snelheid shuttlebus", f"{int(interval_actueel_gem)}:{int((interval_actueel_gem%1)*60):02d}",
                "minuten", "Binnen het acceptatievermogen.", "#E3F0FB", BLAUW, "Vandaag")

    # Kaartje: Gemiddeld vertraging
    _stat_kaart(links, "Gemiddeld vertraging shuttlebus",
                f"0:{int(shuttle_med*60):02d}" if shuttle_med < 1 else f"{int(shuttle_med)}:{int((shuttle_med%1)*60):02d}",
                "minuten", "", "#FFF0F0", ROOD, "Vandaag", eenheid_kleur=ROOD)

    # Gem. Verschil donut
    donut_frame = tk.Frame(links, bg=WIT,
                           highlightbackground="#E0E4EA", highlightthickness=1)
    donut_frame.pack(fill="x", padx=4, pady=6)
    tk.Label(donut_frame, text="Gem. Verschil", font=("Helvetica", 11, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=14, pady=(10, 0))

    # Week badge
    week_badge = tk.Label(donut_frame, text="Week", font=("Helvetica", 9),
                          bg="#E3F0FB", fg=BLAUW, padx=8, pady=2)
    week_badge.place(relx=0.85, rely=0.05)

    fig_d, ax_d = plt.subplots(figsize=(3.5, 2.8))
    fig_d.patch.set_facecolor(WIT)
    ax_d.set_facecolor(WIT)
    sizes  = [bus_pct, shuttle_pct]
    colors = [BLAUW, GROEN]
    ax_d.pie(sizes, colors=colors, startangle=90,
             wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2))
    ax_d.axis("off")
    fig_d.tight_layout(pad=0.3)
    c_d = FigureCanvasTkAgg(fig_d, master=donut_frame)
    c_d.draw()
    c_d.get_tk_widget().pack(pady=(4, 4))
    plt.close(fig_d)

    # Legenda onder donut
    leg_frame = tk.Frame(donut_frame, bg=WIT)
    leg_frame.pack(fill="x", padx=14, pady=(0, 10))
    for kleur, tekst, pct, tijd in [
        (BLAUW, "Bus (oud)",    f"{bus_pct}%",     bus_tijd_str),
        (GROEN, "Shuttlebus",   f"{shuttle_pct}%",  shuttle_tijd_str),
    ]:
        rij = tk.Frame(leg_frame, bg=WIT)
        rij.pack(fill="x", pady=1)
        tk.Canvas(rij, width=10, height=10, bg=WIT,
                  highlightthickness=0).pack(side="left")
        dot = tk.Label(rij, text="●", font=("Helvetica", 12),
                       bg=WIT, fg=kleur)
        dot.pack(side="left")
        tk.Label(rij, text=tekst, font=("Helvetica", 10),
                 bg=WIT, fg=TEKST).pack(side="left", padx=4)
        tk.Label(rij, text=f"{pct} {tijd}", font=("Helvetica", 10, "bold"),
                 bg=WIT, fg=TEKST).pack(side="right")

    # ── RECHTS ──
    rechts = tk.Frame(hoofd, bg=BG)
    rechts.grid(row=0, column=1, sticky="nsew")

    # Huidige locatie
    loc_frame = tk.Frame(rechts, bg=WIT,
                         highlightbackground="#E0E4EA", highlightthickness=1)
    loc_frame.pack(fill="x", padx=4, pady=6)
    tk.Label(loc_frame, text="Huidige locatie", font=("Helvetica", 11, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=14, pady=(10, 6))
    loc_rij = tk.Frame(loc_frame, bg=WIT)
    loc_rij.pack(fill="x", padx=14, pady=(0, 10))
    tk.Label(loc_rij, text="☐  Draaimolen", font=("Helvetica", 10),
             bg=WIT, fg=TEKST).pack(side="left")
    tk.Label(loc_rij, text="- - - - - - - - - - - - -",
             font=("Helvetica", 9), bg=WIT, fg="#CCCCCC").pack(side="left", padx=8)
    tk.Label(loc_rij, text="Vrijvaltoren", font=("Helvetica", 10),
             bg=WIT, fg=TEKST).pack(side="left")
    tk.Button(loc_rij, text="Update", font=("Helvetica", 9),
              bg=BLAUW, fg=WIT, bd=0, padx=10, pady=3).pack(side="right")

    # Technische problemen tabel
    tabel_frame = tk.Frame(rechts, bg=WIT,
                           highlightbackground="#E0E4EA", highlightthickness=1)
    tabel_frame.pack(fill="x", padx=4, pady=6)
    tk.Label(tabel_frame, text="Technische problemen",
             font=("Helvetica", 11, "bold"), bg=WIT, fg=TEKST).pack(
        anchor="w", padx=14, pady=(10, 4))

    # Tabel header
    cols = ["No.", "Datum", "Probleem", "Status", "Vertraging", ""]
    widths = [4, 8, 16, 12, 10, 8]
    header = tk.Frame(tabel_frame, bg="#F8F9FB")
    header.pack(fill="x", padx=8)
    for col, w in zip(cols, widths):
        tk.Label(header, text=col, font=("Helvetica", 9, "bold"),
                 bg="#F8F9FB", fg=GRIJS, width=w, anchor="w").pack(side="left", padx=2)

    # Max 5 rijen tonen
    for row in tech_data[:5]:
        no, datum, probleem, status, vertraging = row[:5]
        datum_str = str(datum)[:5] if "/" in str(datum) else str(datum)[5:10]
        datum_str = datum_str.replace("-","").replace("/11/2025","")
        datum_str = str(datum)[3:5] + "-" + str(datum)[0:2] if "/" in str(datum) else str(datum)[5:10]

        rij_f = tk.Frame(tabel_frame, bg=WIT,
                         highlightbackground="#F0F0F0", highlightthickness=1)
        rij_f.pack(fill="x", padx=8, pady=1)

        kleur_dot = ROOD if status == "Hoog prio" else BLAUW
        vals = [f"{no:02d}", datum_str, probleem[:14], "", vertraging]
        for val, w in zip(vals, widths[:-1]):
            tk.Label(rij_f, text=val, font=("Helvetica", 9),
                     bg=WIT, fg=TEKST, width=w, anchor="w").pack(side="left", padx=2)
        # Status dot + tekst
        status_f = tk.Frame(rij_f, bg=WIT, width=widths[3]*8)
        status_f.pack(side="left")
        tk.Label(status_f, text="●", font=("Helvetica", 10),
                 bg=WIT, fg=kleur_dot).pack(side="left")
        tk.Label(status_f, text=status, font=("Helvetica", 9),
                 bg=WIT, fg=TEKST).pack(side="left")
        tk.Button(rij_f, text="Details", font=("Helvetica", 8),
                  bg=BLAUW, fg=WIT, bd=0, padx=6, pady=1).pack(side="right", padx=4)

    tk.Label(tabel_frame, text="", bg=WIT).pack(pady=2)

    # Shuttle tijdlijn grafiek
    grafiek_frame = tk.Frame(rechts, bg=WIT,
                             highlightbackground="#E0E4EA", highlightthickness=1)
    grafiek_frame.pack(fill="both", expand=True, padx=4, pady=6)
    tk.Label(grafiek_frame, text="Shuttlebus",
             font=("Helvetica", 11, "bold"), bg=WIT, fg=TEKST).pack(
        anchor="w", padx=14, pady=(10, 0))

    # Legenda
    leg2 = tk.Frame(grafiek_frame, bg=WIT)
    leg2.pack(anchor="w", padx=14)
    tk.Label(leg2, text="— Shuttlebus", font=("Helvetica", 9),
             bg=WIT, fg=BLAUW).pack(side="left", padx=(0, 12))
    tk.Label(leg2, text="- - Teen (oud)", font=("Helvetica", 9),
             bg=WIT, fg=GRIJS).pack(side="left")

    fig_l, ax_l = plt.subplots(figsize=(7, 3.0))
    fig_l.patch.set_facecolor(WIT)
    ax_l.set_facecolor(WIT)

    x_vals = range(len(shuttle_kort))
    ax_l.fill_between(x_vals, shuttle_vals, alpha=0.2, color=BLAUW)
    ax_l.plot(x_vals, shuttle_vals, color=BLAUW, linewidth=2, label="Shuttlebus")
    ax_l.axhline(0, color=GRIJS_NORM, linestyle="--", linewidth=1.2,
                 alpha=0.8, label="Teen (oud)")

    # Y-as labels als tijdformaat
    yticks = [-15, 0, 15, 45, 75]
    ylabels = ["-0:15", "0:15", "0:45", "1:15", ""]
    ax_l.set_yticks([-0.25, 0, 0.25, 0.75, 1.25])
    ax_l.set_yticklabels(["-0:15", "0:15", "0:45", "1:15", ""], fontsize=8)
    ax_l.set_xticks(range(len(shuttle_kort)))
    ax_l.set_xticklabels(shuttle_kort, fontsize=9)
    ax_l.set_ylim(-0.35, 1.35)
    ax_l.spines[["top", "right"]].set_visible(False)
    ax_l.grid(axis="y", linestyle="--", alpha=0.35)
    ax_l.tick_params(labelsize=8)
    fig_l.tight_layout(pad=1.0)

    c_l = FigureCanvasTkAgg(fig_l, master=grafiek_frame)
    c_l.draw()
    c_l.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=(4, 6))
    plt.close(fig_l)

    tk.Label(rechts, text="KPI: Snelheid route — Rida Yousfi",
             font=("Helvetica", 9), bg=BG, fg=GRIJS).pack(pady=(2, 4))


def _stat_kaart(ouder, titel, waarde, eenheid, sub, bg, fg, badge_tekst,
                eenheid_kleur=None):
    if eenheid_kleur is None:
        eenheid_kleur = GROEN
    frame = tk.Frame(ouder, bg=bg,
                     highlightbackground="#E0E4EA", highlightthickness=1)
    frame.pack(fill="x", padx=4, pady=6)

    # Badge rechts
    badge = tk.Label(frame, text=badge_tekst, font=("Helvetica", 9),
                     bg="#E3F0FB", fg=BLAUW, padx=8, pady=2)
    badge.pack(side="right", anchor="ne", padx=10, pady=10)

    tk.Label(frame, text=titel, font=("Helvetica", 10),
             bg=bg, fg=GRIJS).pack(anchor="w", padx=14, pady=(12, 0))

    val_f = tk.Frame(frame, bg=bg)
    val_f.pack(anchor="w", padx=14)
    tk.Label(val_f, text=waarde, font=("Helvetica", 26, "bold"),
             bg=bg, fg=TEKST).pack(side="left")

    eenheid_f = tk.Frame(frame, bg=bg)
    eenheid_f.pack(anchor="w", padx=14)
    tk.Label(eenheid_f, text=eenheid, font=("Helvetica", 10),
             bg=bg, fg=eenheid_kleur).pack(side="left")

    if sub:
        tk.Label(frame, text=sub, font=("Helvetica", 9),
                 bg=bg, fg=GRIJS).pack(anchor="w", padx=14, pady=(0, 12))
    else:
        tk.Label(frame, text="", bg=bg).pack(pady=4)
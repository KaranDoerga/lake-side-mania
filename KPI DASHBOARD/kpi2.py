"""
kpi2.py – KPI 2: Wachttijd / Vertraging Bezoeker
Auteur: Milan Lauwers

Geeft een frame terug dat in het hoofddashboard wordt ingesloten.
"""

import tkinter as tk

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from data import df_trein_valid, df_shuttle

# ── Kleuren ────────────────────────────────────────────
BLAUW      = "#378ADD"
GROEN      = "#1D9E75"
ORANJE     = "#E07B00"
LICHTBLAUW = "#B5D4F4"
LICHTGROEN = "#9FE1CB"
BG         = "#F4F6FA"
WIT        = "#FFFFFF"
TEKST      = "#1A1A2E"
GRIJS      = "#888888"

MACH_KLEUREN = {33: "#378ADD", 34: "#D85A30", 35: "#BA7517", 36: "#1D9E75"}

# ── Berekeningen ───────────────────────────────────────
trein_gem    = round(df_trein_valid["vertraging_min"].mean(), 2)
per_mach     = df_trein_valid.groupby("medewerker_id")["vertraging_min"].mean().round(2)
per_dag      = df_trein_valid.groupby("datum")["vertraging_min"].mean().round(2)
per_mach_dag = df_trein_valid.groupby(["datum", "medewerker_id"])["vertraging_min"].mean().round(2).unstack()

shuttle_gem     = round(df_shuttle["vertraging_min"].mean(), 2)
shuttle_per_dag = df_shuttle.groupby("datum")["vertraging_min"].mean().round(2)

trein_dagen  = [d.strftime("%d/%m") for d in sorted(per_dag.index)]
shuttle_kort = [d[:-5] for d in sorted(shuttle_per_dag.index)]

MACH_DATA = {}
for mid in [33, 34, 35, 36]:
    vals = []
    for d in sorted(per_dag.index):
        try:
            v = per_mach_dag.loc[d, mid]
            vals.append(round(float(v), 2) if not np.isnan(v) else np.nan)
        except (KeyError, TypeError):
            vals.append(np.nan)
    MACH_DATA[mid] = vals


# ── Mini-grafiek (voor hoofdscherm) ───────────────────
def mini_grafiek(ax):
    """Kleine lijndiagram die in het hoofdscherm wordt getoond."""
    ax.plot(range(len(trein_dagen)), per_dag.values,
            color=BLAUW, marker="o", markersize=4, linewidth=1.8)
    ax.axhline(trein_gem, color=BLAUW, linestyle="--", linewidth=1, alpha=0.4)
    ax.set_xticks(range(len(trein_dagen)))
    ax.set_xticklabels(trein_dagen, rotation=30, ha="right", fontsize=7)
    ax.set_ylabel("min", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.tick_params(labelsize=7)


# ── KPI-kaart waarde (voor hoofdscherm) ───────────────
def kaart_waarde():
    """Geeft (waarde_tekst, eenheid) terug voor de hoofdkaart."""
    return f"{trein_gem}", "min"


# ── Detailscherm frame ────────────────────────────────
def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    """
    Bouwt het volledige detailscherm voor KPI 2 in het gegeven frame.
    weergave_var: StringVar die de actieve filteroptie bijhoudt.
    """
    for w in ouder.winfo_children():
        w.destroy()

    # Statistieken kaartjes
    verschil = round(trein_gem - shuttle_gem, 2)
    stats = [
        ("Trein gemiddeld",   f"{trein_gem} min",           LICHTBLAUW, BLAUW),
        ("Shuttle gemiddeld", f"{shuttle_gem} min",         LICHTGROEN, GROEN),
        ("Verbetering",       f"{verschil} min",            "#FFF3CD",  ORANJE),
        ("Beste machinist",   f"M36 – {per_mach.get(36)} min", LICHTGROEN, GROEN),
    ]
    stat_frame = tk.Frame(ouder, bg=BG)
    stat_frame.pack(fill="x", pady=(0, 8))
    for i, (lbl, val, bg, fg) in enumerate(stats):
        k = tk.Frame(stat_frame, bg=bg, highlightbackground=fg, highlightthickness=1)
        k.grid(row=0, column=i, padx=6, sticky="nsew")
        stat_frame.columnconfigure(i, weight=1)
        tk.Label(k, text=lbl, font=("Helvetica", 10), bg=bg, fg=fg).pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(k, text=val, font=("Helvetica", 17, "bold"), bg=bg, fg=fg).pack(anchor="w", padx=12, pady=(0, 10))

    # Radiobuttons
    filter_frame = tk.Frame(ouder, bg=BG, pady=6)
    filter_frame.pack(fill="x")
    tk.Label(filter_frame, text="Weergave:", font=("Helvetica", 10, "bold"),
             bg=BG, fg=TEKST).pack(side="left")
    for optie in ["Alle machinisten", "Machinist 33", "Machinist 34",
                  "Machinist 35", "Machinist 36", "Alleen shuttle"]:
        tk.Radiobutton(
            filter_frame, text=optie, variable=weergave_var, value=optie,
            bg=BG, fg=TEKST, selectcolor=BG, font=("Helvetica", 10),
            cursor="hand2", command=lambda: _update(ouder, weergave_var),
        ).pack(side="left", padx=8)

    # Grafiek + conclusie container
    grafiek_container = tk.Frame(ouder, bg=BG)
    grafiek_container.pack(fill="both", expand=True)
    ouder._grafiek_container = grafiek_container
    ouder._conclusie_label   = None

    _update(ouder, weergave_var)


def _update(ouder: tk.Frame, weergave_var: tk.StringVar):
    container = ouder._grafiek_container

    # Verwijder oude grafiek en conclusie
    for w in container.winfo_children():
        w.destroy()
    if ouder._conclusie_label:
        ouder._conclusie_label.destroy()

    weergave = weergave_var.get()
    fig, assen = plt.subplots(1, 3, figsize=(15, 4.0))
    fig.patch.set_facecolor(BG)

    # ── Grafiek 1: lijndiagram ──
    ax1 = assen[0]
    ax1.set_facecolor(WIT)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.set_ylabel("Vertraging (min)", fontsize=9)
    ax1.tick_params(labelsize=8)

    if weergave == "Alle machinisten":
        ax1.plot(range(len(trein_dagen)), per_dag.values,
                 color=BLAUW, marker="o", markersize=5, linewidth=2, label="Trein (gem.)")
        ax1.plot(range(len(trein_dagen), len(trein_dagen) + len(shuttle_kort)),
                 shuttle_per_dag.values, color=GROEN, marker="o",
                 markersize=5, linewidth=2, linestyle="--", label="Shuttle")
        alle = trein_dagen + shuttle_kort
        ax1.set_xticks(range(len(alle)))
        ax1.set_xticklabels(alle, rotation=30, ha="right", fontsize=7)
        ax1.legend(fontsize=8)

    elif weergave == "Alleen shuttle":
        ax1.plot(range(len(shuttle_kort)), shuttle_per_dag.values,
                 color=GROEN, marker="o", markersize=5, linewidth=2)
        ax1.axhline(shuttle_gem, color=GROEN, linestyle="--", linewidth=1, alpha=0.4)
        ax1.set_xticks(range(len(shuttle_kort)))
        ax1.set_xticklabels(shuttle_kort, rotation=30, ha="right")

    else:
        mid   = int(weergave.split()[-1])
        kleur = MACH_KLEUREN[mid]
        ax1.plot(range(len(trein_dagen)), MACH_DATA[mid],
                 color=kleur, marker="o", markersize=5, linewidth=2, label=weergave)
        ax1.axhline(per_mach.get(mid), color=kleur, linestyle="--", linewidth=1, alpha=0.4)
        ax1.set_xticks(range(len(trein_dagen)))
        ax1.set_xticklabels(trein_dagen, rotation=30, ha="right")

    ax1.set_title("Vertraging per dag (min)", fontsize=10, pad=8)

    # ── Grafiek 2: staafgrafiek vergelijking ──
    ax2 = assen[1]
    ax2.set_facecolor(WIT)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    labels  = ["M33", "M34", "M35", "M36", "Shuttle"]
    waarden = [per_mach.get(33), per_mach.get(34), per_mach.get(35), per_mach.get(36), shuttle_gem]
    kleuren = [LICHTBLAUW, LICHTBLAUW, LICHTBLAUW, LICHTGROEN, GROEN]
    randen  = [BLAUW, BLAUW, BLAUW, GROEN, "#0F6E56"]
    bars = ax2.bar(labels, waarden, color=kleuren, edgecolor=randen, linewidth=1.2)
    for bar, val in zip(bars, waarden):
        ax2.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.02, f"{val:.2f}", ha="center", va="bottom", fontsize=9)
    ax2.set_ylabel("Vertraging (min)", fontsize=9)
    ax2.set_title("Gemiddeld: machinisten vs shuttle", fontsize=10, pad=8)
    ax2.tick_params(labelsize=9)

    # ── Grafiek 3: shuttle per dag ──
    ax3 = assen[2]
    ax3.set_facecolor(WIT)
    ax3.spines[["top", "right"]].set_visible(False)
    ax3.grid(axis="y", linestyle="--", alpha=0.35)
    ax3.axhline(0, color="#CCCCCC", linewidth=1)
    s_vals  = [round(v, 2) for v in shuttle_per_dag.values]
    s_kleur = [GROEN if v < 0 else "#FAC775" for v in s_vals]
    s_rand  = ["#0F6E56" if v < 0 else ORANJE for v in s_vals]
    sbars = ax3.bar(range(len(shuttle_kort)), s_vals, color=s_kleur, edgecolor=s_rand, linewidth=1.2)
    for bar, val in zip(sbars, s_vals):
        offset = 0.02 if val >= 0 else -0.07
        ax3.text(bar.get_x() + bar.get_width() / 2, val + offset,
                 f"{val:.2f}", ha="center", va="bottom", fontsize=9)
    ax3.set_xticks(range(len(shuttle_kort)))
    ax3.set_xticklabels(shuttle_kort, rotation=30, ha="right")
    ax3.set_title("Shuttle: vertraging per dag (nov 2025)", fontsize=10, pad=8)
    ax3.set_ylabel("Vertraging (min)", fontsize=9)
    ax3.tick_params(labelsize=9)

    fig.tight_layout(pad=2.0)
    canvas = FigureCanvasTkAgg(fig, master=container)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)
    plt.close(fig)

    # Conclusie
    verschil = round(trein_gem - shuttle_gem, 2)
    tekst = (
        f"Conclusie:  Shuttle gemiddeld {shuttle_gem} min  |  "
        f"Trein {trein_gem} min  |  Verbetering: {verschil} min per halte  |  "
        f"Beste machinist M36 ({per_mach.get(36)} min) scoort nog altijd hoger dan de shuttle."
    )
    ouder._conclusie_label = tk.Label(
        ouder, text=tekst, font=("Helvetica", 10),
        bg="#E8F4FD", fg="#0C4A7C", padx=16, pady=10, anchor="w",
    )
    ouder._conclusie_label.pack(fill="x", pady=(4, 8))

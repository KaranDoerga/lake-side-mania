"""
kpi1.py – KPI 1: Waardering Rit
Auteur: Karan Doerga

Geeft een frame terug dat in het hoofddashboard wordt ingesloten.
"""

import tkinter as tk

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ── Kleuren ────────────────────────────────────────────
BLAUW      = "#1A5FA8"
GROEN      = "#2E7D32"
ROOD       = "#C62828"
GRIJS_NORM = "#9E9E9E"
BG         = "#F4F6FA"
WIT        = "#FFFFFF"
TEKST      = "#1A1A2E"
GRIJS      = "#888888"
NORM       = 8.0

# ── Data laden ─────────────────────────────────────────
_df = pd.read_excel("karan_doerga_trein_logboek.xlsx", sheet_name="Logboek")
_df["datum"] = pd.to_datetime(_df["datum"])

gem_totaal = round(_df["gemiddelde_waardering_rit"].mean(), 2)
n_totaal   = len(_df)
per_dag    = _df.groupby("datum")["gemiddelde_waardering_rit"].mean().round(2)
per_mach   = _df.groupby("medewerker_id").agg(
    gem=("gemiddelde_waardering_rit", "mean"),
    n=("gemiddelde_waardering_rit", "count"),
).round(2)

dag_labels = [d.strftime("%d/%m") for d in sorted(per_dag.index)]


# ── Kaart waarde (voor hoofdscherm) ───────────────────
def kaart_waarde():
    return f"{gem_totaal}", "/ 10"


# ── Mini-grafiek (voor hoofdscherm) ───────────────────
def mini_grafiek(ax):
    ax.plot(range(len(dag_labels)), per_dag.values,
            color=BLAUW, marker="o", markersize=4, linewidth=1.8, label="Totaal gem.")
    ax.axhline(NORM, color=GRIJS_NORM, linestyle="--", linewidth=1, alpha=0.7, label="Norm 8.0")
    ax.set_ylim(5, 10)
    ax.set_xticks(range(len(dag_labels)))
    ax.set_xticklabels(dag_labels, rotation=30, ha="right", fontsize=7)
    ax.set_ylabel("Score", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.tick_params(labelsize=7)


# ── Detailscherm ──────────────────────────────────────
def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    for w in ouder.winfo_children():
        w.destroy()

    # ── Statistieken kaartjes (bovenaan) ──
    stat_frame = tk.Frame(ouder, bg=BG)
    stat_frame.pack(fill="x", pady=(0, 12))

    norm_kleur = GROEN if gem_totaal >= NORM else ROOD
    stats = [
        ("Gemiddelde score",    f"{gem_totaal} / 10", "#E3F0FB", BLAUW),
        ("Aantal waarderingen", f"{n_totaal}",         "#F5F5F5", "#333333"),
        ("Norm",               f"≥ {NORM}",            "#E8F5E9", norm_kleur),
        ("Periode",            "11–17 aug 2025",       "#F5F5F5", "#333333"),
    ]
    for i, (lbl, val, bg, fg) in enumerate(stats):
        k = tk.Frame(stat_frame, bg=bg, highlightbackground="#DDDDDD", highlightthickness=1)
        k.grid(row=0, column=i, padx=6, sticky="nsew")
        stat_frame.columnconfigure(i, weight=1)
        tk.Label(k, text=lbl, font=("Helvetica", 10),
                 bg=bg, fg=GRIJS).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(k, text=val, font=("Helvetica", 20, "bold"),
                 bg=bg, fg=fg).pack(anchor="w", padx=14, pady=(0, 12))

    # ── Grafieken ──
    grafiek_frame = tk.Frame(ouder, bg=BG)
    grafiek_frame.pack(fill="both", expand=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.patch.set_facecolor(BG)

    # Grafiek 1: Lijndiagram waardering per dag
    ax1.set_facecolor(WIT)
    ax1.plot(range(len(dag_labels)), per_dag.values,
             color=BLAUW, marker="o", markersize=6, linewidth=2, label="Totaal gemiddelde")
    ax1.axhline(NORM, color=GRIJS_NORM, linestyle="--", linewidth=1.5, label="Norm 8.0")
    ax1.set_ylim(5, 10)
    ax1.set_xticks(range(len(dag_labels)))
    ax1.set_xticklabels(dag_labels, fontsize=10)
    ax1.set_ylabel("Score", fontsize=10)
    ax1.set_title("Gemiddelde waardering per dag", fontsize=12, pad=10, fontweight="bold")
    ax1.text(0.01, 0.97,
             "Lijndiagram — trend over de pilotweek, alle machinisten gecombineerd",
             transform=ax1.transAxes, fontsize=8, color=GRIJS, va="top")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.tick_params(labelsize=9)

    patch_gem  = mpatches.Patch(color=BLAUW,      label="Totaal gemiddelde")
    patch_norm = mpatches.Patch(color=GRIJS_NORM, label="Norm 8.0")
    ax1.legend(handles=[patch_gem, patch_norm], fontsize=9,
               loc="lower left", frameon=False)

    # Grafiek 2: Staafdiagram per machinist
    ax2.set_facecolor(WIT)
    mach_ids = per_mach.index.tolist()
    gem_vals = per_mach["gem"].tolist()
    n_vals   = per_mach["n"].tolist()
    kleuren  = [GROEN if v >= NORM else ROOD for v in gem_vals]
    x_labels = [f"Machinist {m}\n(n={n})" for m, n in zip(mach_ids, n_vals)]

    bars = ax2.bar(range(len(mach_ids)), gem_vals,
                   color=kleuren, width=0.55, zorder=2)
    ax2.axhline(NORM, color=GRIJS_NORM, linestyle="--", linewidth=1.5, zorder=3)
    ax2.set_ylim(5, 10)
    ax2.set_xticks(range(len(mach_ids)))
    ax2.set_xticklabels(x_labels, fontsize=9)
    ax2.set_ylabel("Score", fontsize=10)
    ax2.set_title("Gemiddelde score per machinist", fontsize=12, pad=10, fontweight="bold")
    ax2.text(0.01, 0.97,
             "Staafdiagram — vergelijking tussen machinisten, streeplijn = norm 8.0",
             transform=ax2.transAxes, fontsize=8, color=GRIJS, va="top")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax2.tick_params(labelsize=9)

    # Waarden boven de balken
    for bar, val in zip(bars, gem_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.05, f"{val:.2f}",
                 ha="center", va="bottom", fontsize=10, fontweight="bold")

    patch_boven = mpatches.Patch(color=GROEN, label="Boven/op norm")
    patch_onder = mpatches.Patch(color=ROOD,  label="Onder norm")
    patch_norm2 = mpatches.Patch(color=GRIJS_NORM, label="Norm 8.0")
    ax2.legend(handles=[patch_boven, patch_onder, patch_norm2],
               fontsize=9, loc="lower right", frameon=False)

    fig.tight_layout(pad=2.5)
    canvas = FigureCanvasTkAgg(fig, master=grafiek_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)
    plt.close(fig)

    # Conclusie
    conclusie = (
        f"Conclusie:  Gem. waardering {gem_totaal}/10 — boven de norm van {NORM}.  |  "
        f"M33 ({per_mach.loc[33,'gem']}), M34 ({per_mach.loc[34,'gem']}), "
        f"M36 ({per_mach.loc[36,'gem']}) scoren boven norm.  |  "
        f"M35 ({per_mach.loc[35,'gem']}) scoort onder de norm."
    )
    tk.Label(
        ouder, text=conclusie, font=("Helvetica", 10),
        bg="#E8F4FD", fg="#0C4A7C", padx=16, pady=10, anchor="w",
    ).pack(fill="x", pady=(6, 8))

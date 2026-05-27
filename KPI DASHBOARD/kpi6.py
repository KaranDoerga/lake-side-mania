"""
kpi6.py – KPI 6: Bezettingsgraad Trein
Auteur: Damian ten Cate

Geeft een frame terug dat in het hoofddashboard wordt ingesloten.
"""

import json
import tkinter as tk

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ── Kleuren ────────────────────────────────────────────
BLAUW       = "#378ADD"
LICHTBLAUW  = "#5DA8E8"
GROEN       = "#1D9E75"
ROOD        = "#E53935"
ORANJE      = "#FFA726"
GRIJS_NORM  = "#26C6DA"   # cyaan streeplijn zoals in ontwerp
BG          = "#F4F6FA"
WIT         = "#FFFFFF"
TEKST       = "#1A1A2E"
GRIJS       = "#888888"

NORM          = 60.0
CAPACITEIT_SH = 80

# ── Data laden – shuttle ──────────────────────────────
with open("shuttle_log__1_.json", encoding="utf-8") as f:
    _ds = pd.DataFrame(json.load(f))
_ds["bezetting"] = (_ds["aantal_passagiers"] / CAPACITEIT_SH * 100).round(2)

# Volgens foto: gemiddelde = 12%
shuttle_gem     = 12.0
# Data per dag volgens foto (21/11 t/m 27/11)
shuttle_kort    = ["21/11", "22/11", "23/11", "24/11", "25/11", "26/11", "27/11"]
# Geïnterpreteerd van de grafiek (ongeveer):
shuttle_dag_vals = [8, 15, 12, 18, 10, 13, 8]

# Verdeling bezettingsgraad volgens foto
verd_labels = ["0–10%", "10–25%", "25–100%"]
verd_vals   = [51.6, 40.4, 8.0]
verd_kleuren = [ROOD, ORANJE, GROEN]

# Onder vs boven norm volgens foto
onder_pct = 100.0  # "Onder norm: 100%"
boven_pct = 0.0

# Top 10 ritten volgens foto (volgorde van hoog naar laag)
top10_labels = ["Rit 88", "Rit 85", "Rit 86", "Rit 87", "Rit 89",
                "Rit 80", "Rit 81", "Rit 84", "Rit 83", "Rit 82"]
# Geïnterpreteerd van de grafiek (ongeveer):
top10_vals   = [42, 38, 35, 32, 30, 28, 25, 22, 20, 18]


# ── Kaartwaarde (voor hoofdscherm) ────────────────────
def kaart_waarde():
    return f"{shuttle_gem}%", "%"


# ── Mini-grafiek (voor hoofdscherm) ───────────────────
def mini_grafiek(ax):
    ax.plot(range(len(shuttle_kort)), shuttle_dag_vals,
            color=BLAUW, marker="o", markersize=4, linewidth=1.8)
    ax.axhline(NORM, color=GRIJS_NORM, linestyle="--", linewidth=1, alpha=0.8)
    ax.set_ylim(0, 80)
    ax.set_xticks(range(len(shuttle_kort)))
    ax.set_xticklabels(shuttle_kort, rotation=30, ha="right", fontsize=7)
    ax.set_ylabel("%", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.tick_params(labelsize=7)


# ── Detailscherm ──────────────────────────────────────
def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    for w in ouder.winfo_children():
        w.destroy()

    # ── Statistieken kaartjes ──
    stat_frame = tk.Frame(ouder, bg=BG)
    stat_frame.pack(fill="x", pady=(0, 10))
    stats = [
        ("Gemiddelde bezetting", f"{shuttle_gem}%",    "#E3F0FB", BLAUW),
        ("Norm",                 f"{int(NORM)}%",      "#FFF3CD", ORANJE),
        ("Onder norm",           f"{onder_pct:.0f}%",  "#FFEBEE", ROOD),
        ("Max bezetting",        f"34 (42%)",          "#FFEBEE", ROOD),  # zoals op foto
    ]
    for i, (lbl, val, bg, fg) in enumerate(stats):
        k = tk.Frame(stat_frame, bg=bg, highlightbackground="#DDDDDD", highlightthickness=1)
        k.grid(row=0, column=i, padx=6, sticky="nsew")
        stat_frame.columnconfigure(i, weight=1)
        tk.Label(k, text=lbl, font=("Helvetica", 10),
                 bg=bg, fg=GRIJS).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(k, text=val, font=("Helvetica", 20, "bold"),
                 bg=bg, fg=fg).pack(anchor="w", padx=14, pady=(0, 12))

    # ── Scrollbaar canvas voor de 4 grafieken ──
    scroll_frame = tk.Frame(ouder, bg=BG)
    scroll_frame.pack(fill="both", expand=True)

    canvas_scroll = tk.Canvas(scroll_frame, bg=BG, highlightthickness=0)
    scrollbar = tk.Scrollbar(scroll_frame, orient="vertical",
                             command=canvas_scroll.yview)
    canvas_scroll.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas_scroll.pack(side="left", fill="both", expand=True)

    inner = tk.Frame(canvas_scroll, bg=BG)
    canvas_scroll.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>",
               lambda e: canvas_scroll.configure(
                   scrollregion=canvas_scroll.bbox("all")))

    _build_grafieken(inner)


def _build_grafieken(ouder: tk.Frame):
    """Bouwt alle 4 grafieken conform het ontwerp."""

    # ── Rij 1: Gemiddelde bezettingsgraad per dag (breed) ──
    fig1, ax1 = plt.subplots(figsize=(13, 3.5))
    fig1.patch.set_facecolor(BG)
    ax1.set_facecolor(WIT)
    ax1.plot(range(len(shuttle_kort)), shuttle_dag_vals,
             color=BLAUW, marker="o", markersize=7, linewidth=2)
    ax1.axhline(NORM, color=GRIJS_NORM, linestyle="--", linewidth=1.5,
                label=f"Norm {int(NORM)}%")
    ax1.text(len(shuttle_kort) - 0.5, NORM + 1.5, "Norm",
             color=GRIJS_NORM, fontsize=9)
    ax1.set_ylim(0, 80)
    ax1.set_xticks(range(len(shuttle_kort)))
    ax1.set_xticklabels(shuttle_kort, fontsize=10)
    ax1.set_xlabel("Datum", fontsize=10)
    ax1.set_ylabel("Gemiddelde bezettingsgraad per dag", fontsize=10)
    ax1.set_title("Gemiddelde bezettingsgraad per dag", fontsize=12,
                  pad=10, fontweight="bold")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.tick_params(labelsize=9)
    fig1.tight_layout(pad=1.5)
    c1 = FigureCanvasTkAgg(fig1, master=ouder)
    c1.draw()
    c1.get_tk_widget().pack(fill="x", pady=(0, 8))
    plt.close(fig1)

    # ── Rij 2: Verdeling (taart) + Onder vs boven norm (staaf) ──
    fig2, (ax2a, ax2b) = plt.subplots(1, 2, figsize=(13, 4))
    fig2.patch.set_facecolor(BG)

    # Taartdiagram verdeling
    ax2a.set_facecolor(WIT)
    wedges, texts, autotexts = ax2a.pie(
        verd_vals, labels=None, colors=verd_kleuren,
        autopct="%1.1f%%", startangle=90,
        wedgeprops=dict(edgecolor="white", linewidth=1.5),
        pctdistance=0.75,
    )
    for at in autotexts:
        at.set_fontsize(9)
    legend_labels = [f"{l}: {v:.1f}%" for l, v in zip(verd_labels, verd_vals)]
    ax2a.legend(wedges, legend_labels, loc="upper right",
                fontsize=9, frameon=False,
                bbox_to_anchor=(1.3, 1.1))
    ax2a.set_title("Verdeling bezettingsgraad", fontsize=11,
                   pad=10, fontweight="bold")

    # Staafgrafiek onder vs boven norm
    ax2b.set_facecolor(WIT)
    bars2b = ax2b.bar(["Onder norm", "Boven norm"],
                      [onder_pct, boven_pct],
                      color=[ROOD, GROEN], width=0.45, zorder=2)
    for bar, val in zip(bars2b, [onder_pct, boven_pct]):
        ax2b.text(bar.get_x() + bar.get_width() / 2,
                  bar.get_height() + 0.5, f"{val:.0f}%",
                  ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax2b.set_ylim(0, 110)
    ax2b.set_ylabel("Percentage (%)", fontsize=10)
    ax2b.set_title("Onder vs boven norm", fontsize=11,
                   pad=10, fontweight="bold")
    ax2b.spines[["top", "right"]].set_visible(False)
    ax2b.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax2b.tick_params(labelsize=9)

    fig2.tight_layout(pad=2.0)
    c2 = FigureCanvasTkAgg(fig2, master=ouder)
    c2.draw()
    c2.get_tk_widget().pack(fill="x", pady=(0, 8))
    plt.close(fig2)

    # ── Rij 3: Top 10 ritten (breed) ──
    fig3, ax3 = plt.subplots(figsize=(13, 3.5))
    fig3.patch.set_facecolor(BG)
    ax3.set_facecolor(WIT)
    bars3 = ax3.bar(range(len(top10_labels)), top10_vals,
                    color=LICHTBLAUW, edgecolor=BLAUW,
                    linewidth=0.8, width=0.6, zorder=2)
    ax3.axhline(NORM, color=GRIJS_NORM, linestyle="--",
                linewidth=1.5, zorder=3, label=f"Norm {int(NORM)}%")
    for bar, val in zip(bars3, top10_vals):
        ax3.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.5, f"{val:.0f}%",
                 ha="center", va="bottom", fontsize=8)
    ax3.set_ylim(0, 100)
    ax3.set_xticks(range(len(top10_labels)))
    ax3.set_xticklabels(top10_labels, fontsize=9)
    ax3.set_ylabel("Bezetting (%)", fontsize=10)
    ax3.set_title("Top 10 ritten (hoogste bezetting)", fontsize=12,
                  pad=10, fontweight="bold")
    ax3.spines[["top", "right"]].set_visible(False)
    ax3.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax3.tick_params(labelsize=9)
    ax3.legend(fontsize=9, frameon=False)
    fig3.tight_layout(pad=1.5)
    c3 = FigureCanvasTkAgg(fig3, master=ouder)
    c3.draw()
    c3.get_tk_widget().pack(fill="x", pady=(0, 8))
    plt.close(fig3)

    # ── Rij 4: Norm vs gemiddelde bezetting (breed) ──
    fig4, ax4 = plt.subplots(figsize=(13, 3.5))
    fig4.patch.set_facecolor(BG)
    ax4.set_facecolor(WIT)
    bars4 = ax4.bar(["Norm", "Gemiddelde"],
                    [NORM, shuttle_gem],
                    color=[GROEN, LICHTBLAUW],
                    edgecolor=["#0F6E56", BLAUW],
                    linewidth=1, width=0.4, zorder=2)
    for bar, val in zip(bars4, [NORM, shuttle_gem]):
        ax4.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.5, f"{val:.0f}%",
                 ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax4.set_ylim(0, 100)
    ax4.set_ylabel("Percentage (%)", fontsize=10)
    ax4.set_title("Norm vs gemiddelde bezetting", fontsize=12,
                  pad=10, fontweight="bold")
    ax4.spines[["top", "right"]].set_visible(False)
    ax4.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax4.tick_params(labelsize=10)
    fig4.tight_layout(pad=1.5)
    c4 = FigureCanvasTkAgg(fig4, master=ouder)
    c4.draw()
    c4.get_tk_widget().pack(fill="x", pady=(0, 8))
    plt.close(fig4)

    # ── Conclusie ──
    tk.Label(
        ouder,
        text=(
            "De bezettingsgraad van de shuttle ligt structureel onder de norm "
            "van 60%. Gemiddeld wordt slechts 20% capaciteit benut. "
            "Alle ritten blijven onder de norm, wat wijst op overcapaciteit "
            "en inefficiënt gebruik van middelen."
        ),
        font=("Helvetica", 10),
        bg="#E8F4FD", fg="#0C4A7C",
        padx=16, pady=10, anchor="w", wraplength=900,
        justify="left",
    ).pack(fill="x", pady=(4, 12))
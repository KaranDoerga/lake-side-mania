"""
kpi5.py – KPI 5: Veiligheid (incidentreductie)
Auteur: Damian Hulsman

Geeft een frame terug dat in het hoofddashboard wordt ingesloten.
"""

import json
import tkinter as tk

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ── Kleuren ────────────────────────────────────────────
GRIJS_LICHT = "#B0BEC5"
GRIJS_DONKER = "#546E7A"
BLAUW        = "#378ADD"
BG           = "#F4F6FA"
WIT          = "#FFFFFF"
TEKST        = "#1A1A2E"
GRIJS        = "#888888"

# ── Data laden – trein ────────────────────────────────
_df = pd.read_excel("dp88.xlsx", sheet_name="Logboek")
_df["datum"]        = pd.to_datetime(_df["datum"])
_df["heeft_inc"]    = _df["technische_status_trein"] != "OK"

trein_inc_per_dag   = _df[_df["heeft_inc"]].groupby("datum").size()
trein_oorzaak       = _df[_df["heeft_inc"]]["technische_status_trein"].value_counts()
trein_totaal_inc    = int(_df["heeft_inc"].sum())
trein_inc_pct       = round(_df["heeft_inc"].sum() / len(_df) * 100, 1)

inc_per_mach        = _df[_df["heeft_inc"]].groupby("medewerker_id").size()
totaal_per_mach     = _df.groupby("medewerker_id").size()
inc_pct_mach        = (inc_per_mach / totaal_per_mach * 100).round(1)

# ── Data laden – shuttle ──────────────────────────────
with open("shuttle_log__1_.json", encoding="utf-8") as f:
    _ds = pd.DataFrame(json.load(f))
_ds["incident_bool"] = _ds["incident"].apply(lambda x: str(x).strip() != "")

def _cat(inc):
    inc = inc.lower()
    if "sensor" in inc:   return "Sensordefect"
    if "power" in inc:    return "Power te laag"
    if "bocht" in inc:    return "Uit de bocht"
    if "wiel" in inc:     return "Afwijking wiel"
    return "Overig"

_ds["oorzaak_cat"] = _ds["incident"].apply(_cat)
shuttle_oorzaak     = _ds[_ds["incident_bool"]]["oorzaak_cat"].value_counts()
shuttle_inc_per_dag = _ds[_ds["incident_bool"]].groupby("datum").size()
shuttle_totaal_inc  = int(_ds["incident_bool"].sum())
shuttle_inc_pct     = round(_ds["incident_bool"].sum() / len(_ds) * 100, 1)
reductie_pct        = round(trein_inc_pct - shuttle_inc_pct, 1)

# Trein dag-labels en waarden (aug 2025)
trein_dag_labels = [d.strftime("%d/%m") for d in sorted(trein_inc_per_dag.index)]
trein_dag_vals   = [trein_inc_per_dag[d] for d in sorted(trein_inc_per_dag.index)]

# Shuttle dag-labels
shuttle_dag_labels = sorted(shuttle_inc_per_dag.index.tolist())
shuttle_dag_kort   = [d[:-5] for d in shuttle_dag_labels]
shuttle_dag_vals   = [shuttle_inc_per_dag[d] for d in shuttle_dag_labels]

# Oorzaak grafiek (gecombineerd trein + shuttle)
alle_oorzaken = set(trein_oorzaak.index) | set(shuttle_oorzaak.index)
oorzaak_labels = sorted(list(alle_oorzaken))
oorzaak_trein  = [trein_oorzaak.get(o, 0) for o in oorzaak_labels]
oorzaak_shuttle = [shuttle_oorzaak.get(o, 0) for o in oorzaak_labels]

# Advies tekst
ADVIES_TEKST = (
    "Op basis van de gegevens blijkt dat sensorfout de meest voorkomende oorzaak van "
    "incidenten is, gevolgd door de noodzaak voor onderhoud en oververhitting. "
    "Er is een stijgende trend waarneembaar in het aantal incidenten over de afgelopen dagen."
)
AANBEVELINGEN = [
    "Implementeer een preventief onderhoudsschema om sensorfouten te minimaliseren",
    "Voer thermische controles uit om oververhitting vroegtijdig te detecteren",
    "Verhoog de frequentie van onderhoudsinspecties tijdens piekperiodes",
    "Train medewerkers in het herkennen van vroege waarschuwingssignalen",
]


# ── Kaartwaarde (voor hoofdscherm) ────────────────────
def kaart_waarde():
    return f"-{reductie_pct}", "%"


# ── Mini-grafiek (voor hoofdscherm) ───────────────────
def mini_grafiek(ax):
    grijzen = [GRIJS_LICHT, GRIJS_DONKER, GRIJS_LICHT, GRIJS_DONKER]
    ax.bar(range(len(trein_dag_labels)), trein_dag_vals,
           color=[GRIJS_LICHT, GRIJS_DONKER, GRIJS_LICHT, GRIJS_DONKER,
                  GRIJS_LICHT, GRIJS_DONKER, GRIJS_LICHT][:len(trein_dag_labels)],
           width=0.6)
    ax.set_ylim(0, 25)
    ax.set_yticks([0, 7, 14, 25])
    ax.set_xticks(range(len(trein_dag_labels)))
    ax.set_xticklabels(trein_dag_labels, rotation=30, ha="right", fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.tick_params(labelsize=7)


# ── Detailscherm ──────────────────────────────────────
def build_detail(ouder: tk.Frame, weergave_var: tk.StringVar):
    for w in ouder.winfo_children():
        w.destroy()

    # Scrollbaar frame
    canvas_scroll = tk.Canvas(ouder, bg=BG, highlightthickness=0)
    scrollbar     = tk.Scrollbar(ouder, orient="vertical", command=canvas_scroll.yview)
    canvas_scroll.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas_scroll.pack(side="left", fill="both", expand=True)
    inner = tk.Frame(canvas_scroll, bg=BG)
    canvas_scroll.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>",
               lambda e: canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all")))

    # ── Rij 1: Incidenten grafiek (links) + Advies (rechts) ──
    rij1 = tk.Frame(inner, bg=BG)
    rij1.pack(fill="x", pady=(0, 8))
    rij1.columnconfigure(0, weight=3)
    rij1.columnconfigure(1, weight=2)

    # LINKS: incidenten per dag staafgrafiek
    links = tk.Frame(rij1, bg=WIT,
                     highlightbackground="#E0E4EA", highlightthickness=1)
    links.grid(row=0, column=0, padx=(0, 6), sticky="nsew")

    tk.Label(links, text="Incidenten", font=("Helvetica", 12, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=14, pady=(12, 4))

    fig1, ax1 = plt.subplots(figsize=(7, 4))
    fig1.patch.set_facecolor(WIT)
    ax1.set_facecolor(WIT)

    kleuren_trein = [GRIJS_LICHT, GRIJS_DONKER, GRIJS_LICHT, GRIJS_DONKER,
                     GRIJS_LICHT, GRIJS_DONKER, GRIJS_LICHT][:len(trein_dag_labels)]
    ax1.bar(range(len(trein_dag_labels)), trein_dag_vals,
            color=kleuren_trein, width=0.6, zorder=2)
    ax1.set_ylim(0, 25)
    ax1.set_yticks([0, 7, 14, 25])
    ax1.set_xticks(range(len(trein_dag_labels)))
    ax1.set_xticklabels(trein_dag_labels, fontsize=10)
    ax1.set_xlabel("Datum", fontsize=10)
    ax1.set_ylabel("Aantal incidenten", fontsize=10)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax1.tick_params(labelsize=9)
    fig1.tight_layout(pad=1.5)

    c1 = FigureCanvasTkAgg(fig1, master=links)
    c1.draw()
    c1.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=(0, 8))
    plt.close(fig1)

    # RECHTS: Advies tekstblok
    rechts = tk.Frame(rij1, bg=WIT,
                      highlightbackground="#E0E4EA", highlightthickness=1)
    rechts.grid(row=0, column=1, padx=(6, 0), sticky="nsew")

    tk.Label(rechts, text="Advies", font=("Helvetica", 12, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=16, pady=(14, 6))

    advies_lbl = tk.Label(rechts, text=ADVIES_TEKST,
                          font=("Helvetica", 10), bg=WIT, fg=TEKST,
                          wraplength=320, justify="left")
    advies_lbl.pack(anchor="w", padx=16, pady=(0, 10))

    tk.Label(rechts, text="Aanbevelingen:", font=("Helvetica", 10, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=16)

    for aanbev in AANBEVELINGEN:
        rij = tk.Frame(rechts, bg=WIT)
        rij.pack(anchor="w", padx=16, pady=2, fill="x")
        tk.Label(rij, text="•", font=("Helvetica", 10),
                 bg=WIT, fg=TEKST).pack(side="left", anchor="n")
        tk.Label(rij, text=aanbev, font=("Helvetica", 10),
                 bg=WIT, fg=TEKST, wraplength=290, justify="left").pack(
            side="left", padx=6)

    tk.Label(rechts, text="KPI: Veiligheid (incidenten) — Damian Hulsman",
             font=("Helvetica", 9), bg=WIT, fg=GRIJS).pack(pady=(12, 14))

    # ── Rij 2: Statistieken kaartjes ──
    stat_frame = tk.Frame(inner, bg=BG)
    stat_frame.pack(fill="x", pady=(0, 8))
    stats = [
        ("Trein incidenten",   f"{trein_totaal_inc}",    "#E3F0FB", BLAUW),
        ("Shuttle incidenten", f"{shuttle_totaal_inc}",  "#E8F5E9", "#1D9E75"),
        ("Trein incident %",   f"{trein_inc_pct}%",      "#FFF3CD", "#E07B00"),
        ("Reductie shuttle",   f"-{reductie_pct}%",      "#E8F5E9", "#1D9E75"),
    ]
    for i, (lbl, val, bg, fg) in enumerate(stats):
        k = tk.Frame(stat_frame, bg=bg,
                     highlightbackground="#DDDDDD", highlightthickness=1)
        k.grid(row=0, column=i, padx=6, sticky="nsew")
        stat_frame.columnconfigure(i, weight=1)
        tk.Label(k, text=lbl, font=("Helvetica", 10),
                 bg=bg, fg=GRIJS).pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(k, text=val, font=("Helvetica", 20, "bold"),
                 bg=bg, fg=fg).pack(anchor="w", padx=14, pady=(0, 10))

    # ── Rij 3: Oorzaak horizontale staafgrafiek (links) + Shuttle per dag (rechts) ──
    rij3 = tk.Frame(inner, bg=BG)
    rij3.pack(fill="x", pady=(0, 8))
    rij3.columnconfigure(0, weight=1)
    rij3.columnconfigure(1, weight=1)

    # LINKS: Oorzaak grafiek (horizontaal, zoals ontwerp)
    oorzaak_frame = tk.Frame(rij3, bg=WIT,
                             highlightbackground="#E0E4EA", highlightthickness=1)
    oorzaak_frame.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
    tk.Label(oorzaak_frame, text="Oorzaak", font=("Helvetica", 12, "bold"),
             bg=WIT, fg=TEKST).pack(anchor="w", padx=14, pady=(12, 4))

    fig2, ax2 = plt.subplots(figsize=(6, 3.5))
    fig2.patch.set_facecolor(WIT)
    ax2.set_facecolor(WIT)
    ax2.barh(oorzaak_labels, oorzaak_trein,
             color=GRIJS_DONKER, height=0.5, zorder=2, label="Trein")
    ax2.set_xlim(0, 28)
    ax2.set_xticks([0, 7, 14, 21, 28])
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(axis="x", linestyle="--", alpha=0.35, zorder=0)
    ax2.tick_params(labelsize=9)
    fig2.tight_layout(pad=1.5)

    c2 = FigureCanvasTkAgg(fig2, master=oorzaak_frame)
    c2.draw()
    c2.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=(0, 8))
    plt.close(fig2)

    # RECHTS: Shuttle incidenten per dag
    shuttle_frame = tk.Frame(rij3, bg=WIT,
                             highlightbackground="#E0E4EA", highlightthickness=1)
    shuttle_frame.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
    tk.Label(shuttle_frame, text="Shuttle incidenten per dag",
             font=("Helvetica", 12, "bold"), bg=WIT, fg=TEKST).pack(
        anchor="w", padx=14, pady=(12, 4))

    fig3, ax3 = plt.subplots(figsize=(6, 3.5))
    fig3.patch.set_facecolor(WIT)
    ax3.set_facecolor(WIT)
    kleuren_sh = [GRIJS_LICHT if i % 2 == 0 else GRIJS_DONKER
                  for i in range(len(shuttle_dag_kort))]
    ax3.bar(range(len(shuttle_dag_kort)), shuttle_dag_vals,
            color=kleuren_sh, width=0.6, zorder=2)
    ax3.set_ylim(0, 8)
    ax3.set_xticks(range(len(shuttle_dag_kort)))
    ax3.set_xticklabels(shuttle_dag_kort, rotation=30, ha="right", fontsize=9)
    ax3.set_ylabel("Aantal incidenten", fontsize=9)
    ax3.spines[["top", "right"]].set_visible(False)
    ax3.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax3.tick_params(labelsize=9)
    fig3.tight_layout(pad=1.5)

    c3 = FigureCanvasTkAgg(fig3, master=shuttle_frame)
    c3.draw()
    c3.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=(0, 8))
    plt.close(fig3)

    # ── Conclusie ──
    tk.Label(
        inner,
        text=(
            f"Conclusie:  Trein {trein_totaal_inc} incidenten ({trein_inc_pct}%)  |  "
            f"Shuttle {shuttle_totaal_inc} incidenten ({shuttle_inc_pct}%)  |  "
            f"Reductie: {reductie_pct}%  |  "
            f"Meest voorkomende oorzaak trein: Onderhoud nodig ({trein_oorzaak.iloc[0]} gevallen)"
        ),
        font=("Helvetica", 10),
        bg="#E8F4FD", fg="#0C4A7C",
        padx=16, pady=10, anchor="w",
    ).pack(fill="x", pady=(4, 12))
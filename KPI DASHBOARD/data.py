"""
data.py – Gedeelde data voor alle KPI-modules.
Importeer dit in elk KPI-bestand:
    from data import df_trein, df_shuttle, ...
"""

import json
import numpy as np
import pandas as pd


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


# ── Trein ──────────────────────────────────────────────
df_trein = pd.read_excel("trein_logboek_uitgewerkt_ma.xlsx", sheet_name="Logboek")
df_trein["gepland_min"]    = df_trein["geplande_aankomsttijd"].apply(_parse_tijd)
df_trein["actueel_min"]    = df_trein["actuele_aankomsttijd"].apply(_parse_tijd)
df_trein["vertraging_min"] = df_trein["actueel_min"] - df_trein["gepland_min"]
df_trein["datum"]          = pd.to_datetime(df_trein["datum"])
df_trein_valid             = df_trein.dropna(subset=["vertraging_min"])

# ── Shuttle ────────────────────────────────────────────
with open("shuttle_log__1_.json", encoding="utf-8") as f:
    df_shuttle = pd.DataFrame(json.load(f))
df_shuttle["gepland_min"]    = df_shuttle["geplande_aankomsttijd"].apply(_parse_tijd)
df_shuttle["actueel_min"]    = df_shuttle["actuele_aankomsttijd"].apply(_parse_tijd)
df_shuttle["vertraging_min"] = df_shuttle["actueel_min"] - df_shuttle["gepland_min"]
df_shuttle                   = df_shuttle[df_shuttle["vertraging_min"].abs() < 30].copy()

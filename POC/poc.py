"""
TSP Proof of Concept - Attractiepark Lake Side Mania
BC2 - Software | Sprint 3 | Datapunt 25

Algoritmes: Brute Force, Nearest Neighbour, 2-opt
Scenario's: 1 = Schoolreisje | 2 = Ochtendrush
Samples:    A (6 attr.) | B (12 attr.) | C (18 attr.)
"""

import itertools
import time
import sqlite3
import os

# ============================================================
# DATABASE CONFIGURATIE
# ============================================================
DB_FILE = "lsm_trein_sw.db"  # Zelfde bestand als create_database.py

# ============================================================
# DATA OPHALEN UIT SQLITE
# ============================================================
def fetch_data_from_db():
    """Haalt attracties en reistijden op uit de SQLite database."""
    
    if not os.path.exists(DB_FILE):
        print(f" Database bestand '{DB_FILE}' niet gevonden!")
        print("Run eerst 'python create_database.py' om de database aan te maken.")
        return None, None
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row  # Voor dictionary-achtige toegang
        cursor = conn.cursor()
        
        # Attracties ophalen
        cursor.execute("""
            SELECT attractie_id, basis_wachttijd_min, behoefte_personen, 
                   is_indoor, prioriteit_kinderen
            FROM tsp_attracties
            ORDER BY attractie_id
        """)
        
        attracties = {}
        for row in cursor.fetchall():
            attracties[row['attractie_id']] = {
                'wachttijd': row['basis_wachttijd_min'],
                'behoefte': row['behoefte_personen'],
                'indoor': row['is_indoor'],
                'kids': row['prioriteit_kinderen']
            }
        
        # Reistijden ophalen
        cursor.execute("""
            SELECT van_attractie_id, naar_attractie_id, 
                   basis_reistijd_min, congestiefactor
            FROM tsp_attractie_reistijd
            ORDER BY van_attractie_id, naar_attractie_id
        """)
        
        reistijd = {}
        for row in cursor.fetchall():
            reistijd[(row['van_attractie_id'], row['naar_attractie_id'])] = {
                'basis': row['basis_reistijd_min'],
                'congestie': float(row['congestiefactor'])
            }
        
        print(f"✓ {len(attracties)} attracties geladen uit database")
        print(f"✓ {len(reistijd)} reistijden geladen uit database")
        
        return attracties, reistijd
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return None, None
    finally:
        if conn:
            conn.close()

# Data ophalen
print("\n" + "="*60)
print("📡 DATA OPHALEN UIT SQLITE DATABASE")
print("="*60)
attracties, reistijd = fetch_data_from_db()

if not attracties or not reistijd:
    print("\n Kon geen data laden uit database. Script wordt afgebroken.")
    exit(1)

# ============================================================
# SAMPLES
# ============================================================
SAMPLE_A = ['A0', 'A2', 'A4', 'A7', 'A12', 'A16', 'A19']       # 6 attracties
SAMPLE_B = ['A0', 'A1', 'A3', 'A4', 'A5', 'A7', 'A10',
            'A12', 'A14', 'A15', 'A16', 'A18', 'A19']           # 12 attracties
SAMPLE_C = ['A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7',
            'A8', 'A10', 'A12', 'A13', 'A14', 'A15', 'A16',
            'A17', 'A18', 'A19']                                  # 18 attracties

# ============================================================
# GEWICHTEN PER SCENARIO
# ============================================================
GEWICHTEN_S1 = {
    'congestie': 1.0,
    'wachttijd': 0.3,
    'behoefte':  1.0,
    'indoor':    5.0,
    'kids':      3.0,
}

GEWICHTEN_S2 = {
    'congestie': 1.0,
    'wachttijd': 0.8,
    'behoefte':  0.5,
    'indoor':    1.0,
    'kids':      0.0,
}

# ============================================================
# SCOREFUNCTIE
# ============================================================
def edge_cost(van: str, naar: str, gew: dict) -> float:
    """Bereken de gewogen kosten van één rit van 'van' naar 'naar'."""
    if (van, naar) not in reistijd:
        print(f"  Waarschuwing: Geen reistijd gevonden voor {van} → {naar}")
        return float('inf')
    
    r = reistijd[(van, naar)]
    a = attracties[naar]
    kosten  = r['basis'] * r['congestie'] * gew['congestie']
    kosten += gew['wachttijd'] * a['wachttijd']
    kosten -= gew['behoefte']  * a['behoefte']
    kosten -= gew['indoor']    * a['indoor']
    kosten -= gew['kids']      * a['kids']
    return kosten

def route_cost(route: list, gew: dict) -> float:
    """Bereken totale kosten van een volledige rondrit (incl. terugkeer naar start)."""
    totaal = sum(edge_cost(route[i], route[i+1], gew) for i in range(len(route) - 1))
    totaal += edge_cost(route[-1], route[0], gew)
    return round(totaal, 2)

# ============================================================
# ALGORITME 1: BRUTE FORCE  O((n-1)!)
# ============================================================
def brute_force(nodes: list, gew: dict):
    """Doorzoekt alle permutaties en geeft de beste route terug."""
    start = nodes[0]
    rest  = nodes[1:]
    best_route, best_cost = None, float('inf')
    for perm in itertools.permutations(rest):
        route = [start] + list(perm)
        cost  = route_cost(route, gew)
        if cost < best_cost:
            best_cost, best_route = cost, route
    return best_route, best_cost

# ============================================================
# ALGORITME 2: NEAREST NEIGHBOUR  
# ============================================================
def nearest_neighbour(nodes: list, gew: dict):
    """Greedy heuristiek: ga altijd naar de goedkoopste onbezochte attractie."""
    start     = nodes[0]
    unvisited = set(nodes[1:])
    route     = [start]
    current   = start
    while unvisited:
        best_next = min(unvisited, key=lambda n: edge_cost(current, n, gew))
        route.append(best_next)
        unvisited.remove(best_next)
        current = best_next
    return route, route_cost(route, gew)

# ============================================================
# ALGORITME 3: 2-OPT   per iteratie
# ============================================================
def two_opt(nodes: list, gew: dict):
    """Verbetert een Nearest Neighbour route door twee kanten om te draaien."""
    route, _ = nearest_neighbour(nodes, gew)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(route) - 1):
            for j in range(i + 1, len(route)):
                new_route = route[:i] + route[i:j+1][::-1] + route[j+1:]
                if route_cost(new_route, gew) < route_cost(route, gew):
                    route    = new_route
                    improved = True
    return route, route_cost(route, gew)

# ============================================================
# RESULTATEN OPSLAAN IN DATABASE
# ============================================================
def save_results_to_db(results):
    """Slaat resultaten op in de SQLite database."""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Oude resultaten verwijderen
        cursor.execute("DELETE FROM tsp_resultaten")
        
        # Nieuwe resultaten invoegen
        for r in results:
            cursor.execute("""
                INSERT INTO tsp_resultaten 
                (scenario, sample, algoritme, route, kosten, tijd_ms, schaalbaarheid)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                r['scenario'], r['sample'], r['algoritme'],
                r['route'], r['kosten'], r['tijd_ms'], r['schaalbaarheid']
            ))
        
        conn.commit()
        print("\n✓ Resultaten opgeslagen in database tabel 'tsp_resultaten'")
        
    except sqlite3.Error as e:
        print(f"\n Kon resultaten niet opslaan: {e}")
    finally:
        if conn:
            conn.close()

# ============================================================
# RUNS
# ============================================================
def run_all():
    scenarios  = [
        ('Scenario 1 (Schoolreisje)', GEWICHTEN_S1),
        ('Scenario 2 (Ochtendrush)',  GEWICHTEN_S2),
    ]
    samples = [
        ('Sample A (6 attr.)',  SAMPLE_A),
        ('Sample B (12 attr.)', SAMPLE_B),
        ('Sample C (18 attr.)', SAMPLE_C),
    ]
    algoritmes = [
        ('Brute Force',       brute_force),
        ('Nearest Neighbour', nearest_neighbour),
        ('2-opt',             two_opt),
    ]

    results = []
    for sc_naam, gew in scenarios:
        for sa_naam, nodes in samples:
            for alg_naam, alg_func in algoritmes:
                if alg_naam == 'Brute Force' and len(nodes) > 10:
                    results.append({
                        'scenario': sc_naam, 'sample': sa_naam, 'algoritme': alg_naam,
                        'route': 'N/A (te groot voor brute force)',
                        'kosten': None, 'tijd_ms': None,
                        'schaalbaarheid': f'Onuitvoerbaar: {len(nodes)-1}! permutaties'
                    })
                    continue

                print(f"\n🔄 Bezig: {alg_naam} - {sa_naam} - {sc_naam}")
                t0 = time.perf_counter()
                route, kosten = alg_func(nodes, gew)
                t1 = time.perf_counter()
                tijd_ms = round((t1 - t0) * 1000, 3)

                route_str = ' → '.join(route) + ' → ' + route[0]
                results.append({
                    'scenario': sc_naam, 'sample': sa_naam, 'algoritme': alg_naam,
                    'route': route_str, 'kosten': kosten, 'tijd_ms': tijd_ms,
                    'schaalbaarheid': f'{len(nodes)-1} attracties bezocht'
                })
                print(f" Voltooid in {tijd_ms} ms - Kosten: {kosten}")

    # Output
    print("\n" + "="*110)
    print("TSP RESULTATEN — Lake Side Mania Shuttlebus")
    print("="*110)
    for r in results:
        print(f"\n[{r['scenario']}] | {r['sample']} | {r['algoritme']}")
        print(f"  Route   : {r['route']}")
        print(f"  Kosten  : {r['kosten']}")
        print(f"  Tijd    : {r['tijd_ms']} ms")
        print(f"  Schaal  : {r['schaalbaarheid']}")
    print("\n" + "="*110)
    
    # Opslaan in database
    save_results_to_db(results)
    
    return results

if __name__ == '__main__':
    run_all()
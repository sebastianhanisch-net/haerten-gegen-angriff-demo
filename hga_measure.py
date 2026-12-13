"""Messzeilen und Auswertung der eingefrorenen Raster (Erzeuger: tools/hga_make_tables.py; Ergebnis: hga_tables.json).

Alle gespeicherten Werte sind ganze Zahlen (Weglängen, Zählungen), erzeugt mit SplitMix64 ohne C-Bibliothek: Neu-Rechnen gibt auf jeder Plattform dieselben
Werte (der Erzeuger `--check` rechnet eine Stichprobe nach). Zeiten stehen nur in der Rohtabelle "rowgen" und nur zur Information, nie in einem Test.

Raster (Zufalls-Seed einer Instanz = SEED_BASE + 10_000_000 * Raster + 100_000 * (10 * Familie + Satz) + Index; Verzögerungsregime: gerader Index mild, ungerader stark):
  regeln  Regeln B, S, A, G, R und Optimum je Familie, Angriffsart, (k, h), Instanzsatz
  budget  Optimum je Härtungsbudget h = 1.. je Instanz (Plateau, Schwelle)
  hc      Falle "Härten schadet": Mehrkosten HC einer gehärteten Kante
  rowgen  Zeilenerzeugung gegen Aufzählung"""

import statistics
import time
from math import comb

import hga_constants as C
import hga_graph as G
import hga_harden as Hd
import hga_rowgen as RG

RASTER_ID = {"regeln": 0, "budget": 1, "hc": 2, "rowgen": 3}
REGELN_COLS = ["fam", "mode", "k", "h", "set", "idx", "m", "lam", "L0", "p", "lnone", "lopt", "lB", "lS", "lA", "lG", "rsum", "n_attack", "tieB", "nopt"]
BUDGET_COLS = ["fam", "mode", "k", "idx", "lam", "L0", "p", "lnone", "lopt", "lG"]       # lopt, lG: Listen über h = 1..hmax
HC_COLS = ["hc", "idx", "lnone", "lopt", "lB", "lS", "lA", "lG"]
ROWGEN_COLS = ["fam", "mode", "k", "h", "idx", "m", "enum", "rowgen", "masters", "cuts", "calls_rg", "calls_enum", "sec_rg", "sec_enum"]

# Messpläne: (Familie, Instanzsätze, Instanzen je Satz, {Angriffsart: [(k, h), ...]})
REGELN_PLAN = [
    ("grid4S", 4, 60, {"verz": [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3)], "entf": [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3)]}),
    ("grid5S", 1, 30, {"verz": [(1, 1), (2, 1), (2, 2), (3, 2)], "entf": [(1, 1), (2, 1), (2, 2), (3, 2)]}),
    ("hubS", 1, 30, {"verz": [(1, 1), (2, 1), (2, 2), (3, 2)], "entf": [(1, 1), (2, 1), (2, 2), (3, 2)]}),
    ("grid4E", 2, 60, {"verz": [(1, 1), (2, 1), (2, 2), (3, 2)], "entf": [(1, 1), (1, 2)]}),
    ("grid5E", 1, 30, {"verz": [(2, 1), (2, 2)]}),
    ("hubE", 1, 30, {"verz": [(2, 1), (2, 2)]}),
]
FAM_ID = {"grid4S": 0, "grid5S": 1, "hubS": 2, "grid4E": 3, "grid5E": 4, "hubE": 5}
BUDGET_PLAN = [("grid4S", 20, {1: 3, 2: 4, 3: 3}), ("grid5S", 10, {2: 4})]
HC_VALUES = C.HC_OPTIONS
HC_N = 60
ROWGEN_PLAN = [("grid4S", 2, 1), ("grid4S", 2, 2), ("grid4S", 2, 3), ("grid4S", 2, 4), ("grid4S", 3, 2), ("grid4S", 3, 3),
               ("grid5S", 2, 2), ("grid5S", 2, 3), ("hubS", 2, 2), ("hubS", 2, 3), ("hubS", 3, 2)]
ROWGEN_N = 12


def instance_seed(raster: str, fam_id: int, set_no: int, idx: int) -> int:
    return C.SEED_BASE + 10_000_000 * RASTER_ID[raster] + 100_000 * (fam_id * 10 + set_no) + idx


def regime_of(idx: int) -> str:
    return "mild" if idx % 2 == 0 else "stark"


def _lam_ok(mode, k, lam):
    return mode == "verz" or k <= lam - 1


# ------------------------------------------------------------------------------------------------------------ Messzeilen
def regeln_row(fam, mode, k, h, set_no, idx):
    """Eine Zeile des Rasters "regeln" oder None, wenn (mode, k) für das Netz nicht erlaubt ist (Entfernung: k <= λ - 1)."""
    seed = instance_seed("regeln", FAM_ID[fam], set_no, idx)
    net, delay = G.make_instance(fam, seed, regime_of(idx))
    lam = G.edge_connectivity(net)
    if not _lam_ok(mode, k, lam):
        return None
    ctx = Hd.Ctx(net, mode, delay, k)
    r = Hd.all_rules(net, ctx, h, seed + 100 * k + h)
    lopt, nopt, _ = Hd.enum_optimum(ctx, h)
    return [fam, mode, k, h, set_no, idx, net.m, lam, r["L0"], r["p"], r["Lnone"], lopt, r["L"]["B"], r["L"]["S"], r["L"]["A"], r["L"]["G"], r["Rsum"],
            r["n_attack"], r["tieB"], nopt]


def budget_row(fam, mode, k, hmax, idx):
    seed = instance_seed("budget", FAM_ID[fam], 0, idx)
    net, delay = G.make_instance(fam, seed, regime_of(idx))
    lam = G.edge_connectivity(net)
    if not _lam_ok(mode, k, lam):
        return None
    ctx = Hd.Ctx(net, mode, delay, k)
    L0, _, p = Hd.base_values(net, ctx)
    lnone = ctx.lstar(())[0]
    lopt, lg = [], []
    for h in range(1, hmax + 1):
        if comb(net.m, h) <= C.ENUM_LIVE_LIMIT:
            opt = Hd.enum_optimum(ctx, h)[0]
            assert RG.row_generation(Hd.Ctx(net, mode, delay, k), h).value == opt, "Zeilenerzeugung weicht von der Aufzählung ab"
        else:
            opt = RG.row_generation(Hd.Ctx(net, mode, delay, k), h).value
        lopt.append(opt)
        lg.append(ctx.lstar(Hd.rule_G(net, ctx, h, seed + 19 + 100 * k + h))[0])
    return [fam, mode, k, idx, lam, L0, p, lnone, lopt, lg]


def hc_row(hc, idx):
    seed = instance_seed("hc", 0, 0, idx)
    net, delay = G.make_instance("grid4S", seed, regime_of(idx))
    ctx = Hd.Ctx(net, "verz", delay, 2, hc=hc)
    r = Hd.all_rules(net, ctx, 1, seed + 5)
    lopt = Hd.enum_optimum(ctx, None, sizes=[0, 1])[0]
    return [hc, idx, r["Lnone"], lopt, r["L"]["B"], r["L"]["S"], r["L"]["A"], r["L"]["G"]]


def rowgen_row(fam, mode, k, h, idx):
    seed = instance_seed("rowgen", FAM_ID[fam], 0, idx)
    net, delay = G.make_instance(fam, seed, regime_of(idx))
    lam = G.edge_connectivity(net)
    if not _lam_ok(mode, k, lam):
        return None
    ce = Hd.Ctx(net, mode, delay, k)
    t0 = time.perf_counter()
    enum = Hd.enum_optimum(ce, h)[0]
    t_enum = time.perf_counter() - t0
    cr = Hd.Ctx(net, mode, delay, k)
    t0 = time.perf_counter()
    rg = RG.row_generation(cr, h)
    t_rg = time.perf_counter() - t0
    return [fam, mode, k, h, idx, net.m, enum, rg.value, rg.masters, len(rg.cuts), cr.counter[0], ce.counter[0], round(t_rg, 3), round(t_enum, 3)]


# ------------------------------------------------------------------------------------------------------------ Auswertung
def rows_of(table):
    """Zeilen einer Tabelle des JSON als Dicts."""
    cols = table["cols"]
    return [dict(zip(cols, r)) for r in table["rows"]]


def cell_stats(rows):
    """Kennzahlen einer Zelle (Instanzen derselben Familie, Angriffsart, (k, h) und desselben Satzes). Gewinn = L*(ohne Härtung) - L*(mit Härtung).
    Anteil einer Regel = mittlerer Gewinn der Regel / mittlerer Gewinn des Optimums (gleiche Instanzen); None, wenn das Optimum im Mittel nichts gewinnt."""
    n = len(rows)
    gain = {nm: [r["lnone"] - r[col] for r in rows] for nm, col in (("opt", "lopt"), ("B", "lB"), ("S", "lS"), ("A", "lA"), ("G", "lG"))}
    gain["R"] = [r["lnone"] - r["rsum"] / C.RANDOM_REPEATS for r in rows]
    go = sum(gain["opt"]) / n
    anteil = {nm: (sum(gain[nm]) / n / go if go > 0 else None) for nm in ("B", "S", "A", "G", "R")}
    return {
        "n": n, "gain_opt": go, "anteil": anteil,
        "null_opt": sum(1 for g in gain["opt"] if g == 0) / n,                      # beste Härtung bringt nichts
        "null_opt_ohne_schaden": sum(1 for r in rows if r["lnone"] == r["L0"]) / n, # davon: der Angriff schadet ohnehin nicht
        "mehrdeutig": sum(1 for r in rows if r["n_attack"] >= 2) / n,
        "tieB": sum(r["tieB"] for r in rows) / n,
        "G_gleich_opt": sum(1 for r in rows if r["lG"] == r["lopt"]) / n,
        "negativ": sum(1 for nm in ("opt", "B", "S", "A", "G") for g in gain[nm] if g < 0),
        "besser_als_opt": sum(1 for r in rows if min(r["lB"], r["lS"], r["lA"], r["lG"]) < r["lopt"]),
    }


def regeln_cells(table):
    """Zellen des Rasters "regeln": {(fam, mode, k, h): {Satz: cell_stats}}."""
    groups = {}
    for r in rows_of(table):
        groups.setdefault((r["fam"], r["mode"], r["k"], r["h"], r["set"]), []).append(r)
    cells = {}
    for (fam, mode, k, h, s), rs in groups.items():
        cells.setdefault((fam, mode, k, h), {})[s] = cell_stats(rs)
    return cells


def pooled_cells(table):
    """Wie `regeln_cells`, aber alle Sätze einer Zelle zusammengelegt: {(fam, mode, k, h): cell_stats}."""
    groups = {}
    for r in rows_of(table):
        groups.setdefault((r["fam"], r["mode"], r["k"], r["h"]), []).append(r)
    return {key: cell_stats(rs) for key, rs in groups.items()}


def spanne(values):
    """(kleinster, Median, größter) der vorhandenen Werte; None, wenn keiner da ist."""
    v = [x for x in values if x is not None]
    return (min(v), statistics.median(v), max(v)) if v else None


def budget_stats(table, fam, mode, k, hmax=None):
    """Je Budget h: Median des verbleibenden Schadens, Mittel des Gewinns, Marge, Anteil ohne Wirkung. Verbleibend = (L*(h) - L0) / (L*(leer) - L0)."""
    rows = [r for r in rows_of(table) if r["fam"] == fam and r["mode"] == mode and r["k"] == k]
    if not rows:
        return None
    hmax = hmax or len(rows[0]["lopt"])
    out = []
    for h in range(1, hmax + 1):
        dmg = [r for r in rows if r["lnone"] > r["L0"]]
        rem = [(r["lopt"][h - 1] - r["L0"]) / (r["lnone"] - r["L0"]) for r in dmg]
        prev = [r["lnone"] if h == 1 else r["lopt"][h - 2] for r in rows]
        out.append({
            "h": h, "n": len(rows), "n_schaden": len(dmg),
            "verbleibend_median": statistics.median(rem) if rem else None,
            "gewinn": sum(r["lnone"] - r["lopt"][h - 1] for r in rows) / len(rows),
            "marge": sum(p - r["lopt"][h - 1] for p, r in zip(prev, rows)) / len(rows),
            "null": sum(1 for r in rows if r["lopt"][h - 1] == r["lnone"]) / len(rows),
            "null_ohne_schaden": sum(1 for r in rows if r["lnone"] == r["L0"]) / len(rows),
            "schwelle_n": sum(1 for r in rows if r["p"] <= h), "schwelle_ok": sum(1 for r in rows if r["p"] <= h and r["lopt"][h - 1] == r["L0"]),
            "p_median": statistics.median(r["p"] for r in rows),
        })
    return out


def hc_stats(table):
    """Je HC: Anteil der Instanzen, in denen die Regel schlechter ist als nichts zu härten (L*(Regel) > L*(leer))."""
    by = {}
    for r in rows_of(table):
        by.setdefault(r["hc"], []).append(r)
    out = {}
    for hc, rs in sorted(by.items()):
        n = len(rs)
        out[hc] = {"n": n, **{nm: sum(1 for r in rs if r[col] > r["lnone"]) / n for nm, col in (("B", "lB"), ("S", "lS"), ("A", "lA"), ("G", "lG"), ("opt", "lopt"))}}
    return out


def rowgen_stats(table):
    """Je Zelle (Angriffsart, Familie, k, h): Zahl gleicher Werte, Mediane der Master-Aufrufe und Dijkstra-Läufe, C(m, h)."""
    by = {}
    for r in rows_of(table):
        by.setdefault((r["mode"], r["fam"], r["k"], r["h"]), []).append(r)
    out = {}
    for key, rs in by.items():
        out[key] = {
            "n": len(rs), "gleich": sum(1 for r in rs if r["enum"] == r["rowgen"]), "comb": comb(rs[0]["m"], key[3]),
            "masters": [min(r["masters"] for r in rs), statistics.median(r["masters"] for r in rs), max(r["masters"] for r in rs)],
            "calls_rg": statistics.median(r["calls_rg"] for r in rs), "calls_enum": statistics.median(r["calls_enum"] for r in rs),
            "sec_rg": statistics.median(r["sec_rg"] for r in rs), "sec_enum": statistics.median(r["sec_enum"] for r in rs),
        }
    return out


def load_tables():
    import json
    from pathlib import Path

    return json.loads((Path(__file__).resolve().parent / "hga_tables.json").read_text(encoding="utf-8"))

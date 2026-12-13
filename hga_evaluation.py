"""Auswertung einer Instanz (live in der App) und Verdikte als reine Funktionen (Art, Text).

Verdikte der eingefrorenen Raster stehen in `hga_verdicts.py`; sie bekommen die Zeilen, nie Zufalls-Seeds."""

from dataclasses import dataclass, field
from math import comb

import hga_constants as C
import hga_graph as G
import hga_harden as Hd
import hga_rowgen as RG

INF = float("inf")


@dataclass(frozen=True)
class Settings:
    family: str = C.DEFAULT_FAMILY
    mode: str = C.DEFAULT_MODE
    regime: str = C.DEFAULT_REGIME
    k: int = C.DEFAULT_K
    h: int = C.DEFAULT_H
    seed: int = C.DEFAULT_SEED


@dataclass
class Analysis:
    settings: Settings
    net: object
    delay: list
    lam: int
    k_eff: int                  # tatsächlich verwendetes k (bei Entfernung höchstens λ - 1, außer im Lehrnetz)
    L0: int                     # Länge ohne Angriff
    path0: list                 # Straßen des kürzesten Weges ohne Angriff
    p: int
    Lnone: float                # L* ohne Härtung
    Xnone: tuple                # ein bester Angriff ohne Härtung
    n_attack: int               # Zahl der gefundenen inklusionsminimalen optimalen Angriffsmengen (Untergrenze)
    rules: dict = field(default_factory=dict)       # Name -> (Härtungsmenge, L*)
    L_random: float = 0.0
    opt_value: float = 0.0
    opt_H: tuple = ()
    rowgen: object = None
    attack_after: dict = field(default_factory=dict)   # Name -> bester Angriff nach der Härtung dieser Regel


def effective_k(family: str, mode: str, k: int, lam: int) -> int:
    """Bei Entfernung höchstens λ - 1 (sonst kann die Störung Quelle und Senke trennen); das Lehrnetz "Drei Wege" ist ein Lehrfall und darf bis k = λ."""
    if mode == "entf" and family != "drei":
        return max(1, min(k, lam - 1))
    return k


def analyse(s: Settings) -> Analysis:
    net, delay = G.make_instance(s.family, s.seed, s.regime)
    lam = G.edge_connectivity(net)
    k = effective_k(s.family, s.mode, s.k, lam)
    h = min(s.h, net.m)
    ctx = Hd.Ctx(net, s.mode, delay, k)
    r = Hd.all_rules(net, ctx, h, s.seed + 100 * k + h)
    rg = RG.row_generation(Hd.Ctx(net, s.mode, delay, k), h) if h > 0 else None
    opt_value = rg.value if rg else r["Lnone"]
    a = Analysis(s, net, delay, lam, k, r["L0"], Hd.base_values(net, ctx)[1], r["p"], r["Lnone"], r["Xnone"], r["n_attack"])
    a.rules = {nm: (tuple(r["H"][nm]), r["L"][nm]) for nm in "BSAG"}
    a.L_random = r["L"]["R"]
    a.opt_value = opt_value
    a.opt_H = tuple(rg.H) if rg else ()
    a.rowgen = rg
    for nm, (H, _) in a.rules.items():
        a.attack_after[nm] = ctx.lstar(H)[1]
    a.attack_after["opt"] = ctx.lstar(a.opt_H)[1]
    return a


def fmt_len(x) -> str:
    """Weglänge für die Anzeige: ganze Zahl oder ∞."""
    return "∞" if x == INF else f"{x:g}"


def fmt_share(x) -> str:
    """Anteil mit Dezimalkomma, zwei Stellen; None als Strich."""
    return "–" if x is None else f"{x:.2f}".replace(".", ",")


def fmt_pct(x) -> str:
    return "–" if x is None else f"{100 * x:.0f} %"


def gain_of(a: Analysis, L) -> float:
    """Gewinn = L*(ohne Härtung) - L*(mit Härtung); bei unendlichem L* ohne Härtung nicht definiert (None)."""
    return None if a.Lnone == INF else a.Lnone - L


def share_of(a: Analysis, L):
    """Anteil des Gewinns einer Regel am Gewinn des Optimums (diese eine Instanz); None, wenn das Optimum nichts gewinnt oder L* ohne Härtung unendlich ist."""
    go = gain_of(a, a.opt_value)
    if go is None or go <= 0:
        return None
    return (a.Lnone - L) / go


# ---------------------------------------------------------------------------------------------------------------- Verdikte (Experiment 1)
def verdict_instance(a: Analysis):
    """Verdikt zur einen Instanz der Seitenleiste. Gewinn 0 des Optimums wird als Plateau gemeldet und nur dann mit Mehrdeutigkeit erklärt, wenn sie gezählt ist."""
    s = a.settings
    if a.settings.h == 0:
        return "info", f"Ohne Härtung (h = 0) bleibt es bei L* = {fmt_len(a.Lnone)}: nichts zu gewinnen, alle Regeln und das Optimum stimmen überein."
    if a.Lnone == INF:
        endlich = a.opt_value != INF
        txt = (f"Ohne Härtung trennt die Störung mit k = {a.k_eff} Kanten Quelle und Senke (L* = ∞, die Regel k ≤ λ − 1 = {a.lam - 1} ist hier absichtlich verletzt). "
               + (f"Die beste Härtung mit h = {s.h} macht L* endlich: {fmt_len(a.opt_value)}." if endlich
                  else f"Auch die beste Härtung mit h = {s.h} Kanten verhindert das nicht: L* bleibt ∞."))
        return ("success" if endlich else "warning"), txt
    go = a.Lnone - a.opt_value
    if go <= 0:
        if a.Lnone == a.L0:
            grund = f"Der beste Angriff schadet hier ohnehin nicht (L* = L0 = {fmt_len(a.L0)}), es gibt nichts zu härten."
        else:
            grund = (f"Der Angriff schadet ({fmt_len(a.L0)} auf {fmt_len(a.Lnone)}), aber keine Menge von {s.h} Kanten trifft alle besten Angriffe: "
                     f"gefunden wurden mindestens {a.n_attack} inklusionsminimale beste Angriffsmengen. Gewinn über 0 verlangt, jeden von ihnen zu treffen.")
        return "warning", f"Keine Härtung mit h = {s.h} senkt L* unter {fmt_len(a.Lnone)} (Plateau). {grund}"
    parts = []
    for nm, label in (("B", "Betweenness"), ("S", "Einzelschaden"), ("G", "gierig")):
        parts.append(f"{label} {fmt_share(share_of(a, a.rules[nm][1]))}")
    wegkanten = f" Der kürzeste Weg hat {a.p} Straßen; ab h = {a.p} wäre der Schaden ganz weg (L* = L0 = {fmt_len(a.L0)})." if s.h < a.p else (
        f" Mit h = {s.h} ≥ p = {a.p} Straßen des kürzesten Weges ist der Schaden ganz weg.")
    return "info", (f"Optimum: L* sinkt von {fmt_len(a.Lnone)} auf {fmt_len(a.opt_value)} (Gewinn {a.Lnone - a.opt_value:g}). Anteil am Gewinn des Optimums, diese eine Instanz: "
                    + ", ".join(parts) + "." + wegkanten + " Spannen über viele Instanzen: Experiment 2.")


# ---------------------------------------------------------------------------------------------------------------- Experiment 3 (Budget live)
def budget_curve(s: Settings, hmax: int = C.H_MAX):
    """Optimum je Budget h = 0..hmax für die Instanz der Seitenleiste (Zeilenerzeugung) und die Wegkantenzahl p. Rückgabe (Liste von L*(h), p, Lnone, L0, k_eff)."""
    net, delay = G.make_instance(s.family, s.seed, s.regime)
    lam = G.edge_connectivity(net)
    k = effective_k(s.family, s.mode, s.k, lam)
    ctx = Hd.Ctx(net, s.mode, delay, k)
    L0, _, p = Hd.base_values(net, ctx)
    vals = [ctx.lstar(())[0]]
    for h in range(1, min(hmax, net.m) + 1):
        vals.append(RG.row_generation(Hd.Ctx(net, s.mode, delay, k), h).value)
    return vals, p, L0, k


def verdict_budget(vals, p, L0):
    """Verdikt zu einer Kurve L*(h): ab h = p ist der Schaden ganz weg (folgt aus der Definition); davor Plateau oder Abstieg."""
    lnone = vals[0]
    hmax = len(vals) - 1
    if lnone == INF:
        return "info", "L* ist ohne Härtung unendlich; die Kurve zeigt, ab welchem Budget die Störung nicht mehr trennen kann."
    if lnone == L0:
        return "info", f"Der beste Angriff schadet hier nicht (L* = L0 = {fmt_len(L0)}); kein Budget bringt etwas."
    weg = [h for h, v in enumerate(vals) if v == L0]
    erst = weg[0] if weg else None
    if erst is not None and erst <= p:
        zusatz = f"Der Schaden ist ab h = {erst} ganz weg (L* = L0 = {fmt_len(L0)}); die Zahl p der Straßen des kürzesten Weges ist {p} und gibt die Obergrenze vor (ab h = p bleibt der Weg ganz gehärtet)."
    elif erst is None:
        zusatz = (f"Bis h = {hmax} bleibt ein Rest: L* = {fmt_len(vals[-1])} gegen L0 = {fmt_len(L0)}; der kürzeste Weg hat p = {p} Straßen"
                  + (f", also liegt h = {hmax} unter p." if hmax < p else "."))
    else:
        zusatz = f"Ab h = {erst}: L* = L0."
    plateau = [h for h in range(1, hmax + 1) if vals[h] == vals[h - 1]]
    pl = f" Ohne Wirkung (L* wie bei h − 1) sind die Budgets h = {', '.join(map(str, plateau))}." if plateau else ""
    return "info", f"L*(h) = {', '.join(fmt_len(v) for v in vals)} für h = 0 bis {hmax}." + pl + " " + zusatz


# ---------------------------------------------------------------------------------------------------------------- Experiment 4 (Entfernen oder Verzögern, live)
def mode_comparison(s: Settings):
    """Dieselbe Instanz mit Verzögerung und mit Entfernung (gleiche Netze, gleiche Verzögerungen): L* ohne Härtung und Optimum je Angriffsart."""
    out = {}
    for mode in ("verz", "entf"):
        a = analyse(Settings(s.family, mode, s.regime, s.k, s.h, s.seed))
        out[mode] = a
    return out


def verdict_modes(cmp):
    v, e = cmp["verz"], cmp["entf"]

    def zeile(a, name):
        if a.Lnone == INF:
            return f"{name}: ohne Härtung L* = ∞ (trennt), mit bester Härtung {fmt_len(a.opt_value)}"
        return f"{name}: L* von {fmt_len(a.Lnone)} auf {fmt_len(a.opt_value)} (Gewinn {a.Lnone - a.opt_value:g})"

    hinweis = ""
    if e.k_eff != e.settings.k:
        hinweis = f" Bei Entfernung wurde k auf {e.k_eff} begrenzt (λ = {e.lam}, k ≤ λ − 1)."
    return "info", f"Gleiche Instanz, k = {v.k_eff}, h = {v.settings.h}: {zeile(v, 'Verzögerung')}; {zeile(e, 'Entfernung')}.{hinweis} Die beiden Angriffsarten sind nicht austauschbar; die Verteilung über viele Instanzen steht darunter."


# ---------------------------------------------------------------------------------------------------------------- Experiment 5 (Härtungskosten, live Lehrnetz)
def hc_lehrnetz(hc: int):
    """Lehrnetz mit drei Wegen, k = 2, Verzögerung 10, Härtungskosten hc je gehärteter Kante: L* nach jeder Einzelhärtung, das Optimum der Größen 0 und 1 und der ganz gehärtete Weg 1."""
    net = G.make_three_ways()
    delay = [10] * 6
    ctx = Hd.Ctx(net, "verz", delay, 2, hc=hc)
    einzel = [ctx.lstar((e,))[0] for e in range(6)]
    ohne = ctx.lstar(())[0]
    opt = Hd.enum_optimum(ctx, None, sizes=[0, 1])[0]
    return {"einzel": einzel, "ohne": ohne, "opt01": opt, "weg1": ctx.lstar((0, 1))[0], "hc": hc}


def verdict_hc_lehrnetz(r):
    n_schlecht = sum(1 for v in r["einzel"] if v > r["ohne"])
    if r["hc"] == 0:
        return "success", f"HC = 0: nach jeder Einzelhärtung L* = {', '.join(map(str, r['einzel']))} (ohne Härtung {r['ohne']}): keine ist schlechter. Der ganz gehärtete Weg 1 gibt {r['weg1']}."
    return ("error" if n_schlecht else "info",
            f"HC = {r['hc']}: nach jeder Einzelhärtung L* = {', '.join(map(str, r['einzel']))} (ohne Härtung {r['ohne']}): {n_schlecht} von 6 sind schlechter als nichts zu härten. "
            f"Das Optimum der Größen 0 und 1 ist {r['opt01']}; der ganz gehärtete Weg 1 gibt {r['weg1']}. Der Schaden kommt aus den Mehrkosten im Normalbetrieb, nicht aus dem Härten.")


# ---------------------------------------------------------------------------------------------------------------- Experiment 6 (Zeilenerzeugung live)
def rowgen_live(s: Settings):
    """Zeilenerzeugung auf der Instanz der Seitenleiste: Runden, Angriffsmengen und, wenn die Aufzählung klein genug ist, der Vergleich mit ihr."""
    import time

    net, delay = G.make_instance(s.family, s.seed, s.regime)
    lam = G.edge_connectivity(net)
    k = effective_k(s.family, s.mode, s.k, lam)
    h = min(max(s.h, 1), net.m)
    cr = Hd.Ctx(net, s.mode, delay, k)
    t0 = time.perf_counter()
    rg = RG.row_generation(cr, h)
    t_rg = time.perf_counter() - t0
    out = {"h": h, "k": k, "m": net.m, "comb": comb(net.m, h), "rg": rg, "calls_rg": cr.counter[0], "t_rg": t_rg, "enum": None}
    if out["comb"] <= C.ENUM_LIVE_LIMIT:
        ce = Hd.Ctx(net, s.mode, delay, k)
        t0 = time.perf_counter()
        out["enum"] = Hd.enum_optimum(ce, h)[0]
        out["t_enum"] = time.perf_counter() - t0
        out["calls_enum"] = ce.counter[0]
    return out


def verdict_rowgen(r):
    rg = r["rg"]

    def t(x):
        return f"{x:,}".replace(",", ".")

    kopf = (f"{rg.masters} Master-Aufrufe und {len(rg.cuts)} Angriffsmengen (Zeilen) gegen {t(r['comb'])} Härtungsmengen C({r['m']}, {r['h']}) der Aufzählung; "
            f"{t(r['calls_rg'])} Dijkstra-Läufe der Trennung.")
    if r["enum"] is None:
        return "info", kopf + f" Die Aufzählung wäre mit über {t(C.ENUM_LIVE_LIMIT)} Mengen live zu lang und wird hier nicht gerechnet."
    gleich = r["enum"] == rg.value
    if gleich:
        return "success", kopf + f" Wert {fmt_len(rg.value)} = Optimum der Aufzählung ({t(r['calls_enum'])} Dijkstra-Läufe)."
    return "error", kopf + f" ABWEICHUNG: Zeilenerzeugung {fmt_len(rg.value)}, Aufzählung {fmt_len(r['enum'])}."



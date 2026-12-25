"""Tabellen, Verdikte und Textbausteine zu den eingefrorenen Rastern (Experiment 2 bis 6). Jedes Verdikt ist eine reine Funktion und bekommt Zeilen, nie Zufalls-Seeds;
jede Zahl im Text wird aus den Zeilen gerechnet. Voraussetzungen (Familie, Angriffsart, k, h, Instanzzahl, unangreifbar und kostenlos) stehen im selben Satz."""

import hga_constants as C
import hga_measure as M

RULES4 = ("B", "S", "A", "G")
RULE_LABEL = {"B": "B Betweenness", "S": "S Einzelschaden", "A": "A bester Angriff", "G": "G gierig"}


def _c(x, nd=2):
    """Zahl mit Dezimalkomma."""
    return "–" if x is None else f"{x:.{nd}f}".replace(".", ",")


def _range(lo, hi):
    return f"{_c(lo)} bis {_c(hi)}" if _c(lo) != _c(hi) else _c(lo)


def _z(n):
    return f"{n} Zelle" if n == 1 else f"{n} Zellen"


def _fam(f):
    return C.FAMILY_INFO[f][0]


def _mode(m):
    return C.MODES[m].split(" (")[0]


def has_cells(table, fam, mode):
    return any(r["fam"] == fam and r["mode"] == mode for r in M.rows_of(table))


def _cells(table, fam, mode, hmin=1):
    """[(k, h, Satz, cell_stats)] einer Familie und Angriffsart, sortiert."""
    out = []
    for (f, md, k, h), sets in M.regeln_cells(table).items():
        if f == fam and md == mode and h >= hmin:
            out += [(k, h, s, st) for s, st in sets.items()]
    return sorted(out, key=lambda x: (x[0], x[1], x[2]))


def weakest(anteil):
    """True, wenn B nicht größer ist als jede andere der Regeln S, A, G (Gleichstand zählt als schwächste)."""
    if anteil["B"] is None:
        return False
    return all(anteil[nm] is not None and anteil["B"] <= anteil[nm] + 1e-12 for nm in ("S", "A", "G"))


# ------------------------------------------------------------------------------------------------------------ Experiment 2
def regeln_view(table, fam, mode):
    """Zeilen der Anzeige und Punkte des Streudiagramms für eine Familie und Angriffsart (alle Zellen mit h >= 1)."""
    cells = _cells(table, fam, mode)
    points = {nm: [st["anteil"][nm] for (_, _, _, st) in cells] for nm in RULES4}
    by = {}
    for k, h, s, st in cells:
        by.setdefault((k, h), []).append(st)
    rows = []
    for (k, h), sts in sorted(by.items()):
        def span(nm, sts=sts):
            v = [x["anteil"][nm] for x in sts if x["anteil"][nm] is not None]
            return _range(min(v), max(v)) if v else "–"

        n_inst = sum(x["n"] for x in sts)
        rows.append({
            "k": k, "h": h, "Sätze × Instanzen": f"{len(sts)} × {sts[0]['n']}" if len({x['n'] for x in sts}) == 1 else f"{len(sts)} Sätze, {n_inst}",
            "B": span("B"), "S": span("S"), "A": span("A"), "G": span("G"),
            "beste Härtung ohne Wirkung": _range(min(x["null_opt"] for x in sts), max(x["null_opt"] for x in sts)),
            "davon Angriff ohne Schaden": _range(min(x["null_opt_ohne_schaden"] for x in sts), max(x["null_opt_ohne_schaden"] for x in sts)),
        })
    return {"fam": fam, "mode": mode, "cells": cells, "points": points, "table": rows}


def verdict_regeln_view(view):
    cells = view["cells"]
    if not cells:
        return "info", "Für diese Familie und Angriffsart gibt es kein eingefrorenes Raster."
    hi = [c for c in cells if c[1] >= 2]
    h1 = [c for c in cells if c[1] == 1]
    parts = [f"{_fam(view['fam'])}, {_mode(view['mode'])}, Härtung unangreifbar und kostenlos, {_z(len(cells))} (k, h, Instanzsatz; je Zelle {cells[0][3]['n']} Instanzen)."]
    if hi:
        sp = []
        for nm in RULES4:
            v = [c[3]["anteil"][nm] for c in hi if c[3]["anteil"][nm] is not None]
            sp.append(f"{RULE_LABEL[nm].split(' ', 1)[0]} {_range(min(v), max(v))}")
        n_weak = sum(1 for c in hi if weakest(c[3]["anteil"]))
        exc = sorted({f"(k = {c[0]}, h = {c[1]})" for c in hi if not weakest(c[3]["anteil"])})
        g_hi = [c[3]["G_gleich_opt"] for c in hi]
        parts.append(f"Bei h ≥ 2 ({_z(len(hi))}) holen die Regeln diesen Anteil am Gewinn der besten Härtung: " + ", ".join(sp) + ". "
                     f"B ist in {n_weak} von {len(hi)} Zellen die schwächste der Regeln B, S, A, G (oder gleichauf; die Zufallsregel R zählt hier nicht mit)" + (f"; nicht in {', '.join(exc)}." if exc else ".")
                     + f" Die Gier trifft das Optimum in {_range(min(g_hi), max(g_hi))} der Instanzen einer Zelle.")
    if h1:
        g_exact = sum(1 for c in h1 if c[3]["G_gleich_opt"] == 1.0)
        parts.append(f"Bei h = 1 ist die Gier in {g_exact} von {len(h1)} Zellen in jeder Instanz gleich dem Optimum (das folgt aus der Definition: Gier mit exakter Bewertung probiert bei h = 1 jede Kante).")
    return "info", " ".join(parts)


def verdict_regeln_gesamt(table):
    """Gesamtbild über alle Familien und beide Angriffsarten, mit der Gegenlage; nur Zellen mit h >= 2, Super-Terminal-Familien."""
    pooled = M.regeln_cells(table)
    res = {}
    n_cells = n_weak = n_over_r = 0
    configs = set()
    exc = []
    for (fam, mode, k, h), sets in pooled.items():
        if h < 2 or not fam.endswith("S"):
            continue
        configs.add((fam, mode, k, h))
        for s, st in sets.items():
            n_cells += 1
            if st["anteil"]["B"] is not None and st["anteil"]["R"] is not None and st["anteil"]["B"] > st["anteil"]["R"]:
                n_over_r += 1
            if weakest(st["anteil"]):
                n_weak += 1
            else:
                exc.append(f"{_fam(fam)}, {_mode(mode)}, k = {k}, h = {h}")
            for nm in RULES4:
                if st["anteil"][nm] is not None:
                    res.setdefault((fam, nm), []).append(st["anteil"][nm])
    def rng(fams, nm):
        v = [x for f in fams for x in res.get((f, nm), [])]
        return _range(min(v), max(v)) if v else "–"

    g3 = [(st["anteil"]["G"], fam, mode, k) for (fam, mode, k, h), sets in pooled.items() if h == 3 and fam.endswith("S") for st in sets.values() if st["anteil"]["G"] is not None]
    g3txt = f" Selbst die gierige Regel holt bei h = 3 nur {_range(min(g3)[0], max(g3)[0])} ({len(g3)} Zellen)." if g3 else ""
    return "info", (
        f"Gesamtbild (Familien mit Super-Terminals, beide Angriffsarten, h ≥ 2, {n_cells} Zellen): Die Regel „höchste globale Betweenness“ B holt {rng(('grid4S', 'grid5S', 'hubS'), 'B')} "
        f"des Gewinns der besten Härtung, im Hub-Netz (46 Kanten) {rng(('hubS',), 'B')}; die Regel „Einzelschaden auf dem kürzesten Weg“ S im Gitter 4×4 {rng(('grid4S',), 'S')}, im Hub-Netz {rng(('hubS',), 'S')}."
        f"{g3txt} B ist in {n_weak} von {n_cells} Zellen die schwächste der vier Regeln B, S, A, G; in {len(exc)} nicht. Die Zufallsregel R zählt dabei nicht mit: B liegt in {n_over_r} von {n_cells} Zellen über ihr. "
        f"Die {n_cells} Zellen sind Instanzsätze von {len(configs)} verschiedenen Konfigurationen (Familie, Angriffsart, k, h), keine {n_cells} unabhängigen Fälle. Das Verdikt gilt für diese erfundenen Familien, k ≤ 3, h ≤ 3 und eine unangreifbare, kostenlose Härtung; "
        "die Betweenness ist hier die globale (nicht auf s-t zugeschnittene) und damit ein bewusst schwacher Vergleichsgegner."
    )


def terminal_table(table):
    """Terminalwahl: je Familienpaar (Ecken / Super-Terminals) und Zelle die Spannen der Anteile, nur Verzögerung."""
    rows = []
    for fam_s, fam_e, cells_ in (("grid4S", "grid4E", ((2, 1), (2, 2), (3, 2))), ("grid5S", "grid5E", ((2, 1), (2, 2))), ("hubS", "hubE", ((2, 1), (2, 2)))):
        for fam in (fam_e, fam_s):
            sel = [(k, h, s, st) for (k, h, s, st) in _cells(table, fam, "verz") if (k, h) in cells_]
            if not sel:
                continue
            row = {"Netz": _fam(fam), "Zellen": f"{len(sel)} (k, h) ∈ {sorted({(k, h) for k, h, _, _ in sel})}".replace("[", "{").replace("]", "}")}
            for nm in RULES4:
                v = [c[3]["anteil"][nm] for c in sel if c[3]["anteil"][nm] is not None]
                row[nm] = _range(min(v), max(v)) if v else "–"
            rows.append(row)
    return rows


def verdict_terminals(table):
    def rng(fam, nm, cells_):
        v = [c[3]["anteil"][nm] for c in _cells(table, fam, "verz") if (c[0], c[1]) in cells_ and c[3]["anteil"][nm] is not None]
        return (min(v), max(v)) if v else None

    cells_ = ((2, 1), (2, 2), (3, 2))
    e, s = rng("grid4E", "B", cells_), rng("grid4S", "B", cells_)
    ge, gs = rng("grid4E", "G", cells_), rng("grid4S", "G", cells_)
    if not (e and s and ge and gs):
        return "info", "Terminalvergleich nicht verfügbar."
    return "info", (f"Gitter 4×4, Verzögerung, k = 2 und 3, h = 1 bis 2 (drei Zellen je Satz): Mit Terminals in den Ecken holt die Betweenness-Regel {_range(*e)} des Gewinns der besten Härtung, "
                    f"mit Super-Quelle und -Senke {_range(*s)}; die gierige Regel {_range(*ge)} gegen {_range(*gs)}. Der Betweenness-Befund hängt an der Terminalwahl; in anderen Netzen "
                    "oder Angriffsarten ist die Terminalwahl nicht gemessen (außer den Zeilen der Tabelle).")


# ------------------------------------------------------------------------------------------------------------ Experiment 3
def budget_table(stats_by_mode):
    rows = []
    for md in ("verz", "entf"):
        for st in (stats_by_mode.get(md) or []):
            rows.append({
                "Angriffsart": _mode(md), "h": st["h"], "Instanzen": st["n"], "verbleibender Schaden (Median)": _c(st["verbleibend_median"]),
                "mittlerer Gewinn": _c(st["gewinn"]), "Marge zu h − 1 (Mittel)": _c(st["marge"]), "beste Härtung ohne Wirkung": _c(st["null"]),
                "p ≤ h: Schaden ganz weg": f"{st['schwelle_ok']} von {st['schwelle_n']}",
            })
    return rows


def verdict_budget_frozen(table):
    curves = []
    for fam, ks in (("grid4S", (1, 2, 3)), ("grid5S", (2,))):
        for md in ("verz", "entf"):
            for k in ks:
                st = M.budget_stats(table, fam, md, k)
                if st:
                    curves.append((fam, md, k, st))
    ok = sum(r["schwelle_ok"] for *_, st in curves for r in st)
    n = sum(r["schwelle_n"] for *_, st in curves for r in st)
    at_p = sum(1 for *_, st in curves if max(st, key=lambda r: r["marge"])["h"] == int(round(st[0]["p_median"])))
    null1 = [st[0]["null"] for *_, st in curves]
    schaden1 = max(st[0]["null_ohne_schaden"] for *_, st in curves)
    s4 = M.budget_stats(table, "grid4S", "entf", 2)
    s5 = M.budget_stats(table, "grid5S", "entf", 2)
    out = [f"Ab h = p (Zahl der Straßen des kürzesten Weges ohne Angriff) ist der Schaden ganz weg: {ok} von {n} Zeilen aus {len(curves)} Kurven (das folgt aus der Definition: ein ganz gehärteter Weg bleibt). ",
           f"Der größte Zugewinn je zusätzlicher Härtung liegt in {at_p} von {len(curves)} Kurven bei h = p (Median); die Kurven stammen aus nur zwei Instanzsätzen (Gitter 4×4 und 5×5 mit Super-Terminals), k und Angriffsart wechseln, die Instanzen nicht. "
           f"Die beste Härtung bringt bei h = 1 in {_range(min(null1), max(null1))} der Instanzen nichts (Plateau), "
           f"davon schadet der Angriff ohnehin nicht in höchstens {_c(schaden1)} der Instanzen. "]
    if s4 and s5:
        out.append(f"Mittlerer Zugewinn je zusätzlicher Härtung, Entfernung, k = 2, h = 1 bis 4: Gitter 4×4 ({s4[0]['n']} Instanzen, p im Median {s4[0]['p_median']:g}) " + " / ".join(_c(r["marge"]) for r in s4)
                   + f"; Gitter 5×5 ({s5[0]['n']} Instanzen, p im Median {s5[0]['p_median']:g}) " + " / ".join(_c(r["marge"]) for r in s5)
                   + ". Der Zugewinn steigt also nicht in jeder Zelle bis h = p.")
    return "info", "".join(out)


# ------------------------------------------------------------------------------------------------------------ Experiment 4
def _gain_by(table, fam, mode, k, h):
    pooled = M.pooled_cells(table).get((fam, mode, k, h))
    return pooled["gain_opt"] if pooled else None


def modes_table(table):
    rows = []
    for fam in ("grid4S", "grid5S", "hubS"):
        gv, ge = _gain_by(table, fam, "verz", 2, 2), _gain_by(table, fam, "entf", 2, 2)
        n = M.pooled_cells(table).get((fam, "verz", 2, 2), {}).get("n")
        rows.append({"Netz": _fam(fam), "Instanzen": n, "Gewinn Verzögerung": _c(gv), "Gewinn Entfernung": _c(ge)})
    return rows


def modes_paired(table, fam):
    """Gepaarte Differenz des Gewinns des Optimums (Verzögerung minus Entfernung) je Instanz bei k = 2, h = 2: (n, Mittel, Standardfehler, Mittel im Regime „stark“)."""
    gains = {md: {(r["set"], r["idx"]): r["lnone"] - r["lopt"] for r in M.rows_of(table) if (r["fam"], r["mode"], r["k"], r["h"]) == (fam, md, 2, 2)} for md in ("verz", "entf")}
    diffs = {key: gains["verz"][key] - gains["entf"][key] for key in gains["verz"] if key in gains["entf"]}
    n = len(diffs)
    if n < 2:
        return None
    mean = sum(diffs.values()) / n
    se = (sum((d - mean) ** 2 for d in diffs.values()) / (n - 1) / n) ** 0.5
    stark = [d for (_, idx), d in diffs.items() if M.regime_of(idx) == "stark"]
    return n, mean, se, (sum(stark) / len(stark) if stark else None)


def verdict_modes_frozen(table):
    rows = modes_table(table)
    parts = [f"{r['Netz']}: Verzögerung {r['Gewinn Verzögerung']}, Entfernung {r['Gewinn Entfernung']}" for r in rows]
    paired = {fam: modes_paired(table, fam) for fam in ("grid4S", "grid5S", "hubS")}
    klar = [_fam(f) for f, p in paired.items() if p and p[2] > 0 and abs(p[1]) > 2 * p[2]]
    offen = [_fam(f) for f, p in paired.items() if p and not (p[2] > 0 and abs(p[1]) > 2 * p[2])]
    if klar and offen:
        bewertung = (f" Der Unterschied je Instanz (Verzögerung minus Entfernung) ist nur in {' und '.join(klar)} deutlich (Betrag über dem Doppelten des Standardfehlers); "
                     f"in {' und '.join(offen)} liegt er innerhalb der Streuung (Instanzzahlen in der Tabelle), die Reihenfolge ist dort nicht gesichert.")
    elif klar:
        bewertung = " Der Unterschied je Instanz (Verzögerung minus Entfernung) ist in allen drei Familien deutlich (Betrag über dem Doppelten des Standardfehlers)."
    else:
        bewertung = " Der Unterschied je Instanz (Verzögerung minus Entfernung) liegt in allen drei Familien innerhalb der Streuung."
    starke = [p[3] for p in paired.values() if p and p[3] is not None]
    if starke and all(abs(x) < 1e-12 for x in starke):
        bewertung += " Im Regime „stark“ (Verzögerung 10 bis 40) ist der Gewinn beider Arten in allen drei Familien gleich; der Unterschied entsteht im Regime „mild“ (Verzögerung 1 bis 10)."
    return "info", ("Mittlerer Gewinn des Optimums (Längeneinheiten) bei k = 2, h = 2, gleiche Netze und gleiche Verzögerungen, Härtung unangreifbar und kostenlos: " + "; ".join(parts)
                    + "." + bewertung + " Nicht gemessen: Netze, in denen die Entfernung trennt, und Entfernung ohne Super-Terminals bei k > 1.")


# ------------------------------------------------------------------------------------------------------------ Experiment 5
def hc_table(stats):
    return [{"HC": hc, "Instanzen": st["n"], **{RULE_LABEL.get(nm, "Optimum"): _c(st[nm]) for nm in ("B", "S", "A", "G", "opt")}} for hc, st in stats.items()]


def verdict_hc_frozen(stats):
    hcs = sorted(stats)
    s0, s1, s8 = stats[hcs[0]], stats[1], stats[hcs[-1]]
    steigt = {nm: all(stats[b][nm] >= stats[a][nm] for a, b in zip(hcs, hcs[1:])) for nm in ("B", "S", "A")}
    wachsen = ("wachsen mit HC in jedem Schritt (das folgt, weil die gewählten Härtungsmengen von B, S und A nicht von HC abhängen)" if all(steigt.values()) else "schwanken mit HC")
    opt_max = max(st["opt"] for st in stats.values())
    g_max = max(st["G"] for st in stats.values())
    return "info", (f"Anteil der {s0['n']} Instanzen (Gitter 4×4, Verzögerung, k = 2, h = 1), in denen die Regel schlechter ist als nichts zu härten. HC = {hcs[0]}: B {_c(s0['B'])}, S {_c(s0['S'])}, A {_c(s0['A'])}, G {_c(s0['G'])}, Optimum {_c(s0['opt'])} "
                    f"(bei kostenloser, unangreifbarer Härtung schadet sie nie, das folgt aus der Definition). HC = 1: B {_c(s1['B'])}, S {_c(s1['S'])}, A {_c(s1['A'])}; HC = {hcs[-1]}: B {_c(s8['B'])}, S {_c(s8['S'])}, A {_c(s8['A'])}; die Anteile von B, S und A {wachsen}. "
                    f"Das Optimum ist nie schlechter als nichts zu härten (die leere Härtung ist erlaubt, das folgt aus der Definition; gemessen für jedes HC höchstens in {_c(opt_max)} der Fälle). "
                    f"Die Gier war es für jedes HC höchstens in {_c(g_max)} der Fälle, kann es aber sein: Im Lehrnetz oben ist bei HC = 3 jede der sechs Einzelhärtungen schlechter als nichts zu härten, auch die gierige Wahl. "
                    "Der Schaden kommt aus den Mehrkosten, nicht aus dem Härten.")


# ------------------------------------------------------------------------------------------------------------ Experiment 6
def rowgen_table(stats):
    rows = []
    for (md, fam, k, h), st in sorted(stats.items()):
        rows.append({
            "Angriffsart": _mode(md), "Netz": _fam(fam), "k": k, "h": h, "Instanzen": st["n"], "gleich der Aufzählung": f"{st['gleich']} von {st['n']}", "C(m, h)": f"{st['comb']:,}".replace(",", "."),
            "Master-Aufrufe (min, Median, max)": f"{st['masters'][0]}, {st['masters'][1]:g}, {st['masters'][2]}",
            "Dijkstra-Läufe Zeilenerzeugung (Median)": f"{st['calls_rg']:,.0f}".replace(",", "."), "Dijkstra-Läufe Aufzählung (Median)": f"{st['calls_enum']:,.0f}".replace(",", "."),
            "Sekunden Zeilenerz. (Median, Rechner der Messung)": _c(st["sec_rg"]), "Sekunden Aufzählung (Median, Rechner der Messung)": _c(st["sec_enum"]),
        })
    return rows


def verdict_rowgen_frozen(stats):
    n = sum(st["n"] for st in stats.values())
    g = sum(st["gleich"] for st in stats.values())
    mlo = min(st["masters"][1] for st in stats.values())
    mhi = max(st["masters"][1] for st in stats.values())
    clo = min(st["comb"] for st in stats.values())
    chi = max(st["comb"] for st in stats.values())
    langsam = sum(1 for st in stats.values() if st["sec_rg"] > st["sec_enum"])
    def tausend(x):
        return f"{x:,}".replace(",", ".")

    return "info", (f"Wert gleich dem Aufzählungsoptimum in {g} von {n} Läufen ({len(stats)} Zellen). Master-Aufrufe (Median je Zelle) {_c(mlo, 1)} bis {_c(mhi, 1)} gegen {tausend(clo)} bis {tausend(chi)} Härtungsmengen der Aufzählung. "
                    f"In Sekunden (Messung des Erzeugerrechners, nicht im Test) ist die Zeilenerzeugung in {langsam} von {len(stats)} Zellen langsamer als die Aufzählung: der Vorteil liegt in der Zahl der Härtungsmengen, "
                    "nicht überall in der Zeit, und nur gegen die Aufzählung gemessen, nicht gegen eine Dualisierung.")


# ------------------------------------------------------------------------------------------------------------ Textbausteine
GRENZEN_MARKDOWN = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Gehärtete Kanten sind unangreifbar und kosten nichts extra.** | Mit Härtungskosten HC im Normalbetrieb schaden die Regeln B, S, A in einem Teil der Instanzen (Experiment 5); „Härten schadet nie“ gilt nur ohne diese Kosten. | – |
| **Die Störung sieht die Härtung und rechnet ihren besten Angriff neu.** | Folgt die Störung einer festen Regel, statt den besten Angriff zu suchen, lautet die Frage anders; so bewertet die Demo `haertung-demo` (Härten durch zusätzliche oder umgehängte Kanten, Kennzahlen R, α\\*, β_c) die Härtung gegen Angriffsregeln, die auf dem gehärteten Netz neu angewendet werden. | `haertung-demo`, `zusammenhang-verstaerken-demo` |
| **Ein Verkehrsteilnehmer fährt den kürzesten Weg; keine Überlastung.** | Ein Braess-Effekt (Härten verschlechtert das Gleichgewicht) braucht einen Fluss mit überlastungsabhängigen Kosten; das ist hier nicht modelliert und nicht gemessen. | – |
| **Die Netze sind erfundene Gitter (4×4, 5×5) und ein Hub-Netz mit 46 Kanten, k ≤ 3, h ≤ 4.** | Größere Netze, andere Kostenspannen und k ≥ 4 sind nicht gemessen („nicht gemessen“ heißt nicht „kein Fall“). Die Zahlen gelten je Familie und sind mit denen anderer Demos nicht vergleichbar. | – |
| **Entfernung trennt nie (k ≤ λ − 1).** | Ab k = λ kann die Störung Quelle und Senke trennen (L* = ∞); das Lehrnetz zeigt es bewusst. Ohne Super-Terminals ist λ klein, k wird dort begrenzt. | – |
| **Das Optimum ist exakt (Aufzählung, Zeilenerzeugung).** | Die Zeilenerzeugung nutzt `scipy.optimize.milp` (HiGHS, `mip_rel_gap = 0`); der Status 0 ist kein Beweis, darum bricht jeder andere Status ab, und die Tests vergleichen mit der Aufzählung. Gemessen nur bis h = 4, k = 3. | – |
| **Eine verwandte Fassung der Frage ist laut Literatur sehr schwer (Worst Case); auf diesen kleinen Netzen rechnet die Demo ihre Fassung exakt.** | Gemessen sind nur kleine Netze (m ≤ 46, h ≤ 4, k ≤ 3). Für kürzeste Wege mit Härtung auf **gerichteten** Netzen mit Härtungskosten 1 je Kante und **beliebigen** Angriffskosten ist die Frage nach Boggio Tomasaz u. a. (Math. Oper. Res. 2026, Satz 4.1) Σ₂ᵖ-vollständig. Der Fall dieser Demo (ungerichtet, Kosten 1 auf beiden Seiten) ist damit nicht entschieden; den Fall mit Einheitskosten auf beiden Seiten nennt der Ausblick der Arbeit als offen. | – |
"""

MATH_INTRO = """
**Gegeben und gesucht.** Gegeben ein ungerichtetes Netz mit Quelle $s$ und Senke $t$, Straßen $E_R$ mit Kosten $c_e \\in \\mathbb{N}$ und (bei Verzögerung) Verzögerungen $d_e$, dazu Unangreifbare Terminal-Kanten der Länge 0.
Gesucht ist eine Härtung $H \\subseteq E_R$ mit $|H| \\le h$, die die Länge des kürzesten Weges nach dem besten Angriff von höchstens $k$ nicht gehärteten Straßen minimiert.

| Symbol | Bedeutung |
|---|---|
| $E_R$ | sperrbare und härtbare Straßen (die Super-Terminal-Kanten gehören nicht dazu) |
| $H$, $h$ | Härtung und ihr Budget |
| $X$, $k$ | Angriff (Störung) und seine Größe |
| $c_e$, $d_e$ | Kosten und Verzögerung der Straße $e$ |
| $\\mathcal{P}_{st}$ | Menge der Wege von $s$ nach $t$ |
| $L^*(H)$ | Weglänge nach dem besten Angriff; $L^*(\\emptyset)$ ohne Härtung, $L_0$ ohne Angriff |
| $p$ | Zahl der Straßen eines kürzesten Weges ohne Angriff |
| $\\lambda$ | kleinste Zahl von Straßen, deren Entfernung $s$ und $t$ trennt |

Die Formulierung ist vollständig bis auf die Wahl der Wege (jeder einfache Weg ist erlaubt) und die Grenzen der Regler ($k \\le \\lambda - 1$ bei Entfernung, $h \\le 4$).
"""

MATH_LITERATUR = """
**Literatur.** Das dreistufige Modell Verteidiger – Angreifer – Betreiber (defender-attacker-defender) für die Härtung von Infrastruktur beschreiben
G. Brown, M. Carlyle, J. Salmerón, K. Wood: „Defending critical infrastructure“, Interfaces 36(6), 2006, S. 530–544 (im Volltext gelesen). Zur Komplexität von Härtungs-Interdiktions-Spielen:
A. Boggio Tomasaz, M. Carvalho, R. Cordone, P. Hosteins: „On the completeness of several fortification-interdiction games in the polynomial hierarchy“, Math. Oper. Res. 51(3), 2026, S. 2445–2467 (gelesen in der frei verfügbaren Fassung arXiv:2406.01756v3, Einleitung, Abschnitt 4 und Ausblick).
"""

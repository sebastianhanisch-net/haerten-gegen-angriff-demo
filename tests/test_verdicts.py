"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle, jeder Zweig und jede Zahl im Text steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nie Zufalls-Seeds. Die Zeilen unten sind von Hand gebaut: ihre Spalten folgen
`hga_measure.REGELN_COLS`, die erwarteten Zahlen im Text sind von Hand gerechnet."""

import hga_constants as C
import hga_evaluation as ev
import hga_measure as M
import hga_verdicts as V

INF = float("inf")


# ------------------------------------------------------------------------------------------------------ Experiment 1 (Analysis)
def _a(mode="verz", k=2, h=2, family="drei"):
    return ev.analyse(ev.Settings(family, mode, "mild", k, h, 35))


def test_verdict_h_null_ist_info_ohne_gewinn():
    kind, text = ev.verdict_instance(_a(h=0))
    assert kind == "info" and "h = 0" in text and "L* = 6" in text


def test_verdict_plateau_ohne_schaden_und_mit_schaden_haben_verschiedene_gruende():
    kind, text = ev.verdict_instance(_a(h=1))                      # Drei Wege, k = 2, h = 1: Schaden 4 → 6, Härtung bringt nichts
    assert kind == "warning" and "Plateau" in text and "schadet (4 auf 6)" in text and "inklusionsminimale" in text
    a = _a(k=1, h=1)                                               # k = 1: L* = 4 = L0, der Angriff schadet nicht
    kind, text = ev.verdict_instance(a)
    assert kind == "warning" and "schadet hier ohnehin nicht" in text and "inklusionsminimale" not in text


def test_verdict_gewinn_nennt_werte_anteile_und_p():
    kind, text = ev.verdict_instance(_a(h=2))
    assert kind == "info" and "von 6 auf 4 (Gewinn 2)" in text and "ab h = 2" not in text
    assert "Mit h = 2 ≥ p = 2 Straßen des kürzesten Weges ist der Schaden ganz weg" in text
    a = _a(family="grid4S")
    kind, text = ev.verdict_instance(a)
    assert kind in ("info", "warning")


def test_verdict_getrennt_endlich_oder_nicht():
    kind, text = ev.verdict_instance(_a(mode="entf", k=3, h=2))
    assert kind == "success" and "L* = ∞" in text and "endlich: 4" in text
    kind, text = ev.verdict_instance(_a(mode="entf", k=3, h=1))
    assert kind == "warning" and "bleibt ∞" in text


def test_fmt_hilfen():
    assert ev.fmt_len(INF) == "∞" and ev.fmt_len(7) == "7" and ev.fmt_len(7.5) == "7.5"
    assert ev.fmt_share(0.456) == "0,46" and ev.fmt_share(None) == "–"
    assert ev.fmt_pct(0.456) == "46 %" and ev.fmt_pct(None) == "–"


def test_anteil_ist_none_wenn_das_optimum_nichts_gewinnt():
    a = _a(h=1)
    assert ev.share_of(a, 6) is None and ev.gain_of(a, 6) == 0
    a = _a(h=2)
    assert ev.share_of(a, 6) == 0 and ev.share_of(a, 4) == 1


def test_effektives_k_grenzfaelle():
    assert ev.effective_k("grid4S", "entf", 3, 3) == 2
    assert ev.effective_k("grid4S", "entf", 1, 3) == 1
    assert ev.effective_k("grid4S", "entf", 2, 1) == 1          # nie unter 1


# ------------------------------------------------------------------------------------------------------ Experiment 3 (Budgetkurve)
def test_verdict_budget_zweige():
    assert "unendlich" in ev.verdict_budget([INF, 4, 4], 2, 4)[1]
    assert "schadet hier nicht" in ev.verdict_budget([4, 4, 4], 2, 4)[1]
    kind, text = ev.verdict_budget([6, 6, 4, 4], 2, 4)
    assert "L*(h) = 6, 6, 4, 4 für h = 0 bis 3" in text and "ab h = 2 ganz weg" in text and "Ohne Wirkung" in text and "h = 1, 3" in text
    kind, text = ev.verdict_budget([9, 8, 7], 5, 4)
    assert "bleibt ein Rest" in text and "h = 2 unter p" in text and "Ohne Wirkung" not in text
    kind, text = ev.verdict_budget([9, 8, 7, 7, 4], 3, 4)          # unter p ganz weg erst bei h = 4 > p: kann nicht folgen, der Zweig meldet es trotzdem
    assert "Ab h = 4: L* = L0" in text


def test_budget_kurve_der_drei_wege():
    vals, p, L0, k = ev.budget_curve(ev.Settings("drei", "verz", "mild", 2, 2, 35))
    assert vals == [6, 6, 4, 4, 4] and p == 2 and L0 == 4 and k == 2          # Handbeispiel: Gewinne 0, 0, 2, 2, 2


# ------------------------------------------------------------------------------------------------------ Experiment 4
def test_verdict_modes_nennt_beide_arten_und_die_begrenzung():
    s = ev.Settings("grid4S", "verz", "mild", 3, 2, 35)
    cmp = ev.mode_comparison(s)
    kind, text = ev.verdict_modes(cmp)
    assert "Verzögerung: L* von" in text and "Entfernung: L* von" in text
    if cmp["entf"].k_eff != 3:
        assert f"auf {cmp['entf'].k_eff} begrenzt" in text


# ------------------------------------------------------------------------------------------------------ Experiment 5 (Lehrnetz)
def test_hc_lehrnetz_werte_des_handbeispiels():
    r = ev.hc_lehrnetz(3)
    assert r["einzel"] == [7, 7, 7, 7, 9, 9] and r["ohne"] == 6 and r["opt01"] == 6 and r["weg1"] == 10
    kind, text = ev.verdict_hc_lehrnetz(r)
    assert kind == "error" and "6 von 6 sind schlechter" in text and "gibt 10" in text
    r1 = ev.hc_lehrnetz(1)
    assert r1["weg1"] == 6
    r0 = ev.hc_lehrnetz(0)
    kind, text = ev.verdict_hc_lehrnetz(r0)
    assert kind == "success" and "keine ist schlechter" in text


# ------------------------------------------------------------------------------------------------------ Experiment 6
def test_verdict_rowgen_zweige():
    class RG:
        masters, cuts, value = 3, [(), (1,)], 4

    r = {"rg": RG, "comb": 2024, "m": 24, "h": 2, "calls_rg": 12, "enum": 4, "calls_enum": 3000}
    kind, text = ev.verdict_rowgen(r)
    assert kind == "success" and "3 Master-Aufrufe und 2 Angriffsmengen" in text and "2.024 Härtungsmengen C(24, 2)" in text and "= Optimum der Aufzählung (3.000 Dijkstra-Läufe)" in text
    kind, text = ev.verdict_rowgen({**r, "enum": 5})
    assert kind == "error" and "ABWEICHUNG" in text and "Aufzählung 5" in text
    kind, text = ev.verdict_rowgen({**r, "enum": None, "comb": 10626})
    assert kind == "info" and "über 2.500 Mengen" in text


# ------------------------------------------------------------------------------------------------------ eingefrorene Raster: Hilfen
def _row(fam, mode, k, h, set_no, idx, lnone, lopt, lB, lS, lA, lG, L0=4, p=2, tieB=0, n_attack=1):
    return [fam, mode, k, h, set_no, idx, 24, 4, L0, p, lnone, lopt, lB, lS, lA, lG, 10 * lnone, n_attack, tieB, 1]


def _table(rows):
    return {"cols": M.REGELN_COLS, "rows": rows}


def test_weakest_gleichstand_zaehlt_und_none_nicht():
    assert V.weakest({"B": 0.2, "S": 0.5, "A": 0.5, "G": 0.9})
    assert V.weakest({"B": 0.5, "S": 0.5, "A": 0.5, "G": 0.5})
    assert not V.weakest({"B": 0.6, "S": 0.5, "A": 0.9, "G": 0.9})
    assert not V.weakest({"B": None, "S": None, "A": None, "G": None})
    assert not V.weakest({"B": 0.1, "S": None, "A": 0.5, "G": 0.5})


def test_regeln_view_zaehlt_schwaechste_zellen_und_nennt_die_ausnahme():
    rows = []
    for idx in range(2):                  # Zelle (k = 2, h = 2): L* ohne Härtung 10, Optimum 6 (Gewinn 4); B gewinnt 1, S 3, A 2, G 4
        rows.append(_row("grid4S", "verz", 2, 2, 0, idx, 10, 6, 9, 7, 8, 6))
    for idx in range(2):                  # Zelle (k = 2, h = 3): B gewinnt mehr als S, A und G (Ausnahme)
        rows.append(_row("grid4S", "verz", 2, 3, 0, idx, 10, 4, 5, 8, 8, 8))
    view = V.regeln_view(_table(rows), "grid4S", "verz")
    assert len(view["cells"]) == 2
    kind, text = V.verdict_regeln_view(view)
    assert "2 Zellen" in text and "je Zelle 2 Instanzen" in text
    assert "B ist in 1 von 2 Zellen die schwächste der Regeln B, S, A, G" in text and "die Zufallsregel R zählt hier nicht mit" in text and "(k = 2, h = 3)" in text
    assert view["table"][0]["B"] == "0,25" and view["table"][0]["G"] == "1,00" and view["table"][0]["S"] == "0,75"
    assert V.has_cells(_table(rows), "grid4S", "verz") and not V.has_cells(_table(rows), "grid4S", "entf")


def test_regeln_view_h1_zaehlt_zellen_in_denen_g_immer_das_optimum_trifft():
    rows = [_row("grid4S", "verz", 2, 1, 0, 0, 10, 8, 10, 9, 9, 8), _row("grid4S", "verz", 2, 1, 0, 1, 10, 8, 10, 9, 9, 8),
            _row("grid4S", "verz", 3, 1, 0, 0, 12, 9, 12, 10, 10, 10), _row("grid4S", "verz", 3, 1, 0, 1, 12, 9, 12, 10, 10, 9)]
    kind, text = V.verdict_regeln_view(V.regeln_view(_table(rows), "grid4S", "verz"))
    assert "Bei h = 1 ist die Gier in 1 von 2 Zellen in jeder Instanz gleich dem Optimum" in text


def test_regeln_view_ohne_zellen():
    kind, text = V.verdict_regeln_view(V.regeln_view(_table([]), "hubS", "entf"))
    assert kind == "info" and "kein eingefrorenes Raster" in text


def test_regeln_gesamt_nennt_die_vier_regeln_die_zufallsregel_und_die_konfigurationen():
    """Zwei Zellen (k = 2, h = 2) und (k = 2, h = 3) mit Super-Terminals: B gewinnt in der ersten nichts (nicht über R), in der zweiten mehr als S, A, G und mehr als R."""
    rows = []
    for idx in range(2):
        rows.append(_row("grid4S", "verz", 2, 2, 0, idx, 10, 6, 10, 7, 8, 6))
    for idx in range(2):
        rows.append(_row("grid4S", "verz", 2, 3, 0, idx, 10, 4, 5, 8, 8, 8))
    kind, text = V.verdict_regeln_gesamt(_table(rows))
    assert kind == "info"
    assert "B ist in 1 von 2 Zellen die schwächste der vier Regeln B, S, A, G; in 1 nicht." in text
    assert "Die Zufallsregel R zählt dabei nicht mit: B liegt in 1 von 2 Zellen über ihr." in text     # R gewinnt in den Handzeilen nichts (rsum = 10 · lnone)
    assert "Instanzsätze von 2 verschiedenen Konfigurationen" in text and "keine 2 unabhängigen Fälle" in text


def test_grenzen_nennen_die_komplexitaet_nur_fuer_den_bewiesenen_fall():
    assert "aber nicht hier" not in V.GRENZEN_MARKDOWN
    assert "Worst Case); auf diesen kleinen Netzen rechnet die Demo ihre Fassung exakt" in V.GRENZEN_MARKDOWN and "m ≤ 46, h ≤ 4, k ≤ 3" in V.GRENZEN_MARKDOWN
    # Satz 4.1 gilt für gerichtete Netze und beliebige Angriffskosten; der Fall mit Einheitskosten auf beiden Seiten ist laut Ausblick offen
    assert "**gerichteten** Netzen" in V.GRENZEN_MARKDOWN and "**beliebigen** Angriffskosten" in V.GRENZEN_MARKDOWN and "als offen" in V.GRENZEN_MARKDOWN
    assert "oder Σ₃ᵖ" not in V.GRENZEN_MARKDOWN and "Zusammenfassung gelesen" not in V.MATH_LITERATUR and "prüfen" not in V.MATH_LITERATUR


def test_modes_frozen_nennt_deutlich_nur_wenn_der_unterschied_ueber_der_streuung_liegt():
    def zeilen(fam, vz, en):
        out = []
        for idx in range(6):
            lv, le = 10 - vz[idx], 10 - en[idx]
            out.append(_row(fam, "verz", 2, 2, 0, idx, 10, lv, lv, lv, lv, lv))
            out.append(_row(fam, "entf", 2, 2, 0, idx, 10, le, le, le, le, le))
        return out

    rows = zeilen("grid4S", [4, 5, 4, 5, 4, 5], [2, 2, 2, 2, 2, 2])          # Differenz 2, 3, 2, 3, 2, 3: Mittel 2,5, Standardfehler 0,22: deutlich
    rows += zeilen("grid5S", [3, 1, 3, 1, 3, 1], [2, 2, 2, 2, 2, 2])         # Differenz 1, −1, 1, −1, 1, −1: Mittel 0, Standardfehler 0,45: nicht deutlich
    rows += zeilen("hubS", [4, 4, 0, 0, 4, 4], [0, 0, 0, 0, 0, 0])           # Differenz 4, 4, 0, 0, 4, 4; im Regime „stark“ (idx 1, 3, 5): 4, 0, 4
    n, mean, se, stark = V.modes_paired(_table(rows), "grid5S")
    assert n == 6 and abs(mean) < 1e-12 and 0.44 < se < 0.46 and abs(stark + 1) < 1e-12
    n, mean, se, stark = V.modes_paired(_table(rows), "hubS")
    assert n == 6 and abs(mean - 8 / 3) < 1e-12 and abs(stark - 8 / 3) < 1e-12
    kind, text = V.verdict_modes_frozen(_table(rows))
    assert "nur in Gitter 4×4, Super-Terminals und Hub-Netz, Super-Terminals deutlich" in text
    assert "in Gitter 5×5, Super-Terminals liegt er innerhalb der Streuung" in text and "die Reihenfolge ist dort nicht gesichert" in text
    assert "Im Regime „stark“" not in text                                         # die Differenz im Regime „stark“ ist nicht in allen Familien 0
    nur_null = zeilen("grid4S", [4, 4, 4, 4, 4, 4], [4, 4, 4, 4, 4, 4]) + zeilen("grid5S", [2] * 6, [2] * 6) + zeilen("hubS", [1] * 6, [1] * 6)
    kind, text = V.verdict_modes_frozen(_table(nur_null))
    assert "Im Regime „stark“ (Verzögerung 10 bis 40) ist der Gewinn beider Arten in allen drei Familien gleich" in text and "innerhalb der Streuung" in text


def test_hc_und_rowgen_verdikte_nennen_ihre_zahlen():
    stats = {hc: {"n": 60, "B": 0.1 * i, "S": 0.2, "A": 0.3, "G": 0.0, "opt": 0.0} for i, hc in enumerate(C.HC_OPTIONS)}
    kind, text = V.verdict_hc_frozen(stats)
    assert "60 Instanzen" in text and "HC = 0: B 0,00" in text and "HC = 8: B 0,50" in text and "wachsen mit HC in jedem Schritt" in text and "höchstens in 0,00 der Fälle" in text
    assert "folgt, weil die gewählten Härtungsmengen von B, S und A nicht von HC abhängen" in text
    assert "Die Gier war es für jedes HC höchstens in 0,00 der Fälle, kann es aber sein" in text and "weil beide die Mehrkosten mitrechnen" not in text
    stats[5]["S"] = 0.1                                            # S fällt von 0,2 auf 0,1: die Aussage „wächst“ darf nicht mehr stehen
    assert "schwanken mit HC" in V.verdict_hc_frozen(stats)[1]
    rg = {("verz", "grid4S", 2, 2): {"n": 12, "gleich": 12, "comb": 276, "masters": [2, 3, 5], "calls_rg": 100, "calls_enum": 5000, "sec_rg": 0.5, "sec_enum": 0.1},
          ("verz", "grid4S", 3, 3): {"n": 12, "gleich": 11, "comb": 2024, "masters": [3, 4, 9], "calls_rg": 200, "calls_enum": 90000, "sec_rg": 0.2, "sec_enum": 3.0}}
    kind, text = V.verdict_rowgen_frozen(rg)
    assert "in 23 von 24 Läufen" in text and "3,0 bis 4,0" in text and "276 bis 2.024" in text and "in 1 von 2 Zellen langsamer" in text
    assert len(V.rowgen_table(rg)) == 2

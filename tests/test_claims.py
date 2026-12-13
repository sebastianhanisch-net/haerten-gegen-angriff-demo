"""Jede Zahl in README und App wird hier aus `hga_tables.json` neu gerechnet (Bänder, nie Punktwerte, wo ein Zufalls-Seed die Zahl bestimmt).

Zuordnung Aussage -> Test steht in der README, Abschnitt „Welche Zahl wird wo geprüft“. Die Tabellen sind eingefroren (Erzeuger `tools/hga_make_tables.py`),
darum sind Aussagen über ihre Zahlen exakt prüfbar; die Plattformunabhängigkeit der Werte zeigt `tests/test_tables.py` (Nachrechnen einer Stichprobe)."""

import pytest

import hga_measure as M
import hga_verdicts as V

T = M.load_tables()
CELLS = M.regeln_cells(T["regeln"])
POOLED = M.pooled_cells(T["regeln"])


def _anteile(fam, nm, hmin=1, hmax=9, modes=("verz", "entf"), ks=(1, 2, 3)):
    return [s["anteil"][nm] for (f, md, k, h), sets in CELLS.items() if f == fam and md in modes and hmin <= h <= hmax and k in ks
            for s in sets.values() if s["anteil"][nm] is not None]


def _band(values, lo, hi):
    assert values, "keine Zellen"
    assert lo <= min(values) and max(values) <= hi, (min(values), max(values), lo, hi)
    return values


# ------------------------------------------------------------------------------------------------------ Umfang der Messung
def test_umfang_der_raster():
    assert {k: len(v["rows"]) for k, v in T.items() if k != "meta"} == {"regeln": 3720, "budget": 140, "hc": 360, "rowgen": 264}
    assert sum(1 for r in M.rows_of(T["regeln"]) if r["fam"] == "grid4S") == 2400


def test_zusammenhang_und_wegkanten_je_familie():
    """Netzfamilien-Tabelle der README: λ und p (Zahl der Straßen des kürzesten Weges ohne Angriff) über alle gemessenen Instanzen."""
    erwartet = {"grid4S": ((4, 4), (3, 5)), "grid5S": ((5, 5), (4, 5)), "hubS": ((8, 12), (1, 3)), "grid4E": ((2, 2), (6, 6)), "grid5E": ((2, 2), (8, 10)), "hubE": ((2, 4), (1, 4))}
    rows = M.rows_of(T["regeln"])
    for fam, (lam, p) in erwartet.items():
        rr = [r for r in rows if r["fam"] == fam]
        assert (min(r["lam"] for r in rr), max(r["lam"] for r in rr)) == lam, fam
        assert (min(r["p"] for r in rr), max(r["p"] for r in rr)) == p, fam


def test_kein_gewinn_ist_negativ_und_keine_regel_schlaegt_das_optimum():
    for (fam, mode, k, h), sets in CELLS.items():
        for s in sets.values():
            assert s["negativ"] == 0 and s["besser_als_opt"] == 0


# ------------------------------------------------------------------------------------------------------ Experiment 2: Regeln
def test_betweenness_im_gitter_holt_einen_bruchteil():
    _band(_anteile("grid4S", "B", hmin=2), 0.10, 0.41)
    _band(_anteile("grid4S", "B", hmin=2, modes=("verz",)), 0.15, 0.32)
    _band(_anteile("grid4S", "B", hmin=2, modes=("entf",)), 0.10, 0.41)


def test_betweenness_im_hub_netz_holt_fast_nichts():
    _band(_anteile("hubS", "B", hmin=2), 0.02, 0.035)        # README: 0,02 bis 0,03 bei h ≥ 2 (bei h = 1 liegt B im Hub-Netz mit Super-Terminals bei 0,00)
    _band(_anteile("hubS", "B", hmin=1, hmax=1), 0.0, 0.0)
    _band(_anteile("hubE", "B", hmin=1), 0.0, 0.01)


def test_betweenness_gitter_4x4_gilt_mit_super_terminals_mit_ecken_ist_es_weniger():
    _band(_anteile("grid4E", "B", hmin=2), 0.0, 0.12)
    assert len(_anteile("grid4E", "B", hmin=2)) == 6


def test_betweenness_liegt_ueber_der_zufallsregel_ausser_im_hub_netz():
    """B ist in 28 von 32 Zellen (Super-Terminals, h ≥ 2) über R; die 4 Zellen darunter sind die des Hub-Netzes."""
    ueber = []
    for (fam, mode, k, h), sets in CELLS.items():
        if h < 2 or not fam.endswith("S"):
            continue
        for s in sets.values():
            ueber.append((fam, s["anteil"]["B"] > s["anteil"]["R"]))
    assert len(ueber) == 32 and sum(1 for _, u in ueber if u) == 28
    assert all(fam == "hubS" for fam, u in ueber if not u) and sum(1 for fam, _ in ueber if fam == "hubS") == 4
    _, text = V.verdict_regeln_gesamt(T["regeln"])
    assert "B liegt in 28 von 32 Zellen über ihr" in text and "B ist in 26 von 32 Zellen die schwächste der vier Regeln B, S, A, G" in text
    assert "Instanzsätze von 14 verschiedenen Konfigurationen" in text


def test_einzelschaden_ist_im_hub_netz_stark_und_im_gitter_schwankend():
    _band(_anteile("hubS", "S", hmin=2), 0.94, 1.0)
    s = _anteile("grid4S", "S", hmin=2)
    assert 0.25 <= min(s) <= 0.27 and 0.90 <= max(s) <= 0.92


def test_gier_bei_h_3_holt_im_gitter_nur_einen_teil():
    g = _anteile("grid4S", "G", hmin=3, hmax=3)
    assert len(g) == 8
    _band(g, 0.24, 0.65)
    _band(_anteile("grid4S", "G", hmin=3, hmax=3, modes=("entf",)), 0.24, 0.39)
    _band(_anteile("grid4S", "G", hmin=3, hmax=3, modes=("verz",)), 0.45, 0.65)


def test_gier_bei_h_1_ist_gleich_dem_optimum_folgt_aus_der_definition():
    for (fam, mode, k, h), sets in CELLS.items():
        if h == 1:
            assert all(s["G_gleich_opt"] == 1.0 for s in sets.values()), (fam, mode, k)


def test_gier_trifft_das_optimum_bei_h_2_und_3_nur_in_einem_teil_der_instanzen():
    h2 = [s["G_gleich_opt"] for (f, md, k, h), sets in CELLS.items() if f == "grid4S" and h == 2 for s in sets.values()]
    h3 = [s["G_gleich_opt"] for (f, md, k, h), sets in CELLS.items() if f == "grid4S" and h == 3 for s in sets.values()]
    _band(h2, 0.54, 0.78)
    _band(h3, 0.07, 0.44)


def test_betweenness_ist_nicht_ueberall_die_schwaechste_regel():
    n = weak = 0
    ausnahmen = []
    for (fam, mode, k, h), sets in CELLS.items():
        if h < 2 or not fam.endswith("S"):
            continue
        for s in sets.values():
            n += 1
            if V.weakest(s["anteil"]):
                weak += 1
            else:
                ausnahmen.append((fam, mode, k, h))
    assert (n, weak) == (32, 26)
    assert len(ausnahmen) == 6 and {a[:2] for a in ausnahmen} <= {("grid4S", "entf"), ("grid5S", "entf")}
    assert sum(1 for a in ausnahmen if a[3] == 3) == 3 and sum(1 for a in ausnahmen if a[3] == 2) == 3     # README: bei h = 3 ist A schwächer, bei h = 2 in drei Zellen A oder S


def test_ausnahmen_bei_h_3_sind_a_bei_h_2_a_oder_s():
    for (fam, mode, k, h), sets in CELLS.items():
        if h < 2 or not fam.endswith("S"):
            continue
        for s in sets.values():
            if V.weakest(s["anteil"]):
                continue
            kleinste = min(("S", "A", "G"), key=lambda nm: s["anteil"][nm])
            if h == 3:
                assert kleinste == "A"
            else:
                assert kleinste in ("A", "S")


def test_terminalwahl_aendert_den_betweenness_befund():
    zellen = ((2, 1), (2, 2), (3, 2))
    def b(fam):
        return [s["anteil"]["B"] for (f, md, k, h), sets in CELLS.items() if f == fam and md == "verz" and (k, h) in zellen for s in sets.values()]
    ecken, super_ = b("grid4E"), b("grid4S")
    assert len(ecken) == 6 and len(super_) == 12
    _band(ecken, 0.0, 0.09)
    _band(super_, 0.10, 0.32)
    assert max(ecken) < min(super_)


def test_plateau_der_besten_haertung_bei_h_1_und_kein_schadenfreier_angriff():
    for mode in ("verz", "entf"):
        for k in (1, 2):
            null = [s["null_opt"] for (f, md, kk, h), sets in CELLS.items() if f == "grid4S" and md == mode and kk == k and h == 1 for s in sets.values()]
            ohne = [s["null_opt_ohne_schaden"] for (f, md, kk, h), sets in CELLS.items() if f == "grid4S" and md == mode and kk == k and h == 1 for s in sets.values()]
            assert len(null) == 4 and 0.40 <= min(null) and max(null) <= 0.85
            if k == 1:
                assert 0.04 <= min(ohne) and max(ohne) <= 0.09       # k = 1: ein Teil der Plateaus ist ein Angriff ohne Schaden (L* = L0), keine Mehrdeutigkeit
            else:
                assert max(ohne) == 0.0                              # k = 2: jedes Plateau hat einen schädlichen, mehrdeutigen besten Angriff (nur Gitter 4×4 mit Super-Terminals)


def test_plateau_im_gitter_4x4_mit_ecken_ist_bei_k_2_fast_nicht_vorhanden_und_h_3_hat_480_instanzen():
    ecken = [s["null_opt"] for (f, md, k, h), sets in CELLS.items() if f == "grid4E" and h == 1 and k == 2 for s in sets.values()]
    _band(ecken, 0.03, 0.07)
    assert len(ecken) == 2
    h3 = [r for r in M.rows_of(T["regeln"]) if r["fam"] == "grid4S" and r["h"] == 3]
    assert len(h3) == 480 and {r["k"] for r in h3} == {3} and all(r["lopt"] < r["lnone"] for r in h3)
    # h = 3 in anderen Familien ist nicht gemessen
    assert not [r for r in M.rows_of(T["regeln"]) if r["h"] == 3 and r["fam"] != "grid4S"]


def test_a_bei_k_1_h_1_ist_exakt_und_bei_k_2_h_1_nicht_mehr():
    for (fam, mode, k, h), sets in CELLS.items():
        if (k, h) == (1, 1):
            assert all(s["anteil"]["A"] == 1.0 and s["anteil"]["S"] == 1.0 for s in sets.values()), (fam, mode)
    _band(_anteile("grid4S", "A", hmin=1, hmax=1, ks=(2,)), 0.71, 0.88)
    _band(_anteile("grid5S", "A", hmin=1, hmax=1, ks=(2,)), 0.87, 0.94)
    _band(_anteile("hubS", "A", hmin=1, hmax=1, ks=(2,)), 0.99, 1.0)
    _band(_anteile("grid4E", "A", hmin=1, hmax=1, ks=(2,)), 0.97, 0.99)         # README: mit Ecken 0,98


def test_gleichstaende_der_betweenness_an_der_schnittstelle_und_mehrdeutige_angriffe():
    tie = [s["tieB"] for sets in CELLS.values() for s in sets.values()]
    assert len(tie) == 72 and 0.0 <= min(tie) and max(tie) <= 0.14
    meh = [s["mehrdeutig"] for sets in CELLS.values() for s in sets.values()]
    assert 0.19 <= min(meh) and max(meh) <= 0.98


def test_beste_haertung_ohne_wirkung_je_budget():
    n1 = [s["null_opt"] for (f, md, k, h), sets in CELLS.items() if f == "grid4S" and h == 1 for s in sets.values()]
    _band(n1, 0.43, 0.84)
    n2 = [s["null_opt"] for (f, md, k, h), sets in CELLS.items() if h == 2 for s in sets.values()]
    _band(n2, 0.0, 0.37)
    n3 = [s["null_opt"] for (f, md, k, h), sets in CELLS.items() if h == 3 for s in sets.values()]
    assert n3 and max(n3) == 0.0


def test_einzelschaden_bei_h_gleich_p_im_gitter_ist_der_schwelleneffekt():
    """S härtet bei h = 3 meist den ganzen kürzesten Weg (p im Median 3): daher 0,84 bis 0,91; der Rest bis 1 fehlt, wo p > 3 ist oder Mehrdeutigkeit bleibt."""
    s = _anteile("grid4S", "S", hmin=3, hmax=3)
    _band(s, 0.83, 0.92)
    assert M.budget_stats(T["budget"], "grid4S", "verz", 2)[0]["p_median"] == 3


# ------------------------------------------------------------------------------------------------------ Experiment 3: Budget
def _curves():
    return [(fam, md, k, M.budget_stats(T["budget"], fam, md, k)) for fam, ks in (("grid4S", (1, 2, 3)), ("grid5S", (2,))) for md in ("verz", "entf") for k in ks]


def test_schwelle_ab_h_gleich_p_ist_der_schaden_ganz_weg():
    ok = sum(r["schwelle_ok"] for *_, st in _curves() for r in st)
    n = sum(r["schwelle_n"] for *_, st in _curves() for r in st)
    assert ok == n == 160


def test_groesster_zugewinn_liegt_in_jeder_kurve_bei_h_gleich_p():
    for fam, md, k, st in _curves():
        beste = max(st, key=lambda r: r["marge"])["h"]
        assert beste == int(round(st[0]["p_median"])), (fam, md, k)


def test_plateau_bei_h_1_und_zugewinn_der_entfernung():
    null1 = [st[0]["null"] for *_, st in _curves()]
    _band(null1, 0.44, 0.81)
    s4 = M.budget_stats(T["budget"], "grid4S", "entf", 2)
    s5 = M.budget_stats(T["budget"], "grid5S", "entf", 2)
    assert [round(r["marge"], 2) for r in s4] == [0.55, 0.75, 5.10, 0.20]
    assert [round(r["marge"], 2) for r in s5] == [0.80, 0.40, 0.60, 4.00]
    assert s5[1]["marge"] < s5[0]["marge"]            # 5×5: der Zugewinn fällt von h = 1 auf h = 2 (Gegenlesen C3)
    assert s4[1]["marge"] > s4[0]["marge"]            # 4×4: er steigt


def test_die_acht_kurven_stammen_aus_zwei_instanzsaetzen_und_das_verdikt_sagt_es():
    n = {(fam, md, k): M.budget_stats(T["budget"], fam, md, k)[0]["n"] for fam, md, k, _ in _curves()}
    assert len(n) == 8 and {v for (fam, _, _), v in n.items() if fam == "grid4S"} == {20} and {v for (fam, _, _), v in n.items() if fam == "grid5S"} == {10}
    _, text = V.verdict_budget_frozen(T["budget"])
    assert "in 8 von 8 Kurven bei h = p" in text and "nur zwei Instanzsätzen (Gitter 4×4 und 5×5 mit Super-Terminals)" in text


# ------------------------------------------------------------------------------------------------------ Experiment 4: Entfernen oder Verzögern
def test_entfernen_gegen_verzoegern_haengt_an_der_familie():
    g = {fam: (POOLED[(fam, "verz", 2, 2)]["gain_opt"], POOLED[(fam, "entf", 2, 2)]["gain_opt"]) for fam in ("grid4S", "grid5S", "hubS")}
    assert round(g["grid4S"][0], 2) == 2.46 and round(g["grid4S"][1], 2) == 1.88
    assert round(g["grid5S"][0], 2) == 1.90 and round(g["grid5S"][1], 2) == 1.77
    assert round(g["hubS"][0], 2) == 2.93 and round(g["hubS"][1], 2) == 3.20
    assert g["grid4S"][0] > g["grid4S"][1] and g["hubS"][0] < g["hubS"][1]


def test_unterschied_verzoegern_entfernen_ist_nur_im_gitter_4x4_deutlich_und_entsteht_im_regime_mild():
    """Gepaart je Instanz: Gitter 4×4 +0,58 (Standardfehler 0,10, 240 Instanzen), Gitter 5×5 +0,13 (0,23, 30), Hub-Netz −0,27 (0,20, 30); im Regime „stark“ ist die Differenz in allen drei Familien 0."""
    p = {fam: V.modes_paired(T["regeln"], fam) for fam in ("grid4S", "grid5S", "hubS")}
    assert [p[f][0] for f in ("grid4S", "grid5S", "hubS")] == [240, 30, 30]
    assert round(p["grid4S"][1], 2) == 0.58 and round(p["grid4S"][2], 2) == 0.10
    assert round(p["grid5S"][1], 2) == 0.13 and round(p["grid5S"][2], 2) == 0.23
    assert round(p["hubS"][1], 2) == -0.27 and round(p["hubS"][2], 2) == 0.20
    assert abs(p["grid4S"][1]) > 2 * p["grid4S"][2] and abs(p["grid5S"][1]) < 2 * p["grid5S"][2] and abs(p["hubS"][1]) < 2 * p["hubS"][2]
    assert all(abs(x[3]) < 1e-12 for x in p.values())
    _, text = V.verdict_modes_frozen(T["regeln"])
    assert "nur in Gitter 4×4, Super-Terminals deutlich" in text and "innerhalb der Streuung" in text and "Im Regime „stark“" in text


# ------------------------------------------------------------------------------------------------------ Experiment 5: Härtungskosten
def test_haertungskosten_null_schadet_nie_und_mit_kosten_schaden_b_s_a():
    hc = M.hc_stats(T["hc"])
    assert all(hc[0][nm] == 0 for nm in ("B", "S", "A", "G", "opt"))
    assert [round(hc[1][nm], 2) for nm in "BSA"] == [0.20, 0.05, 0.03]
    assert [round(hc[8][nm], 2) for nm in "BSA"] == [0.50, 0.73, 0.77]
    for nm in "BSA":
        werte = [hc[x][nm] for x in sorted(hc)]
        assert werte == sorted(werte)
    assert all(hc[x]["G"] == 0 and hc[x]["opt"] == 0 for x in hc)       # Optimum: folgt aus der Definition (leere Härtung erlaubt); Gier: nur gemessen, nicht gefolgert (Lehrnetz: tests/test_verdicts.py)


# ------------------------------------------------------------------------------------------------------ Experiment 6: Zeilenerzeugung
def test_zeilenerzeugung_gleich_aufzaehlung_in_allen_laeufen():
    st = M.rowgen_stats(T["rowgen"])
    assert len(st) == 22 and sum(s["n"] for s in st.values()) == 264 and sum(s["gleich"] for s in st.values()) == 264


def test_zeilenerzeugung_braucht_wenige_master_aufrufe_gegen_viele_haertungsmengen():
    st = M.rowgen_stats(T["rowgen"])
    meds = [s["masters"][1] for s in st.values()]
    _band(meds, 2.0, 6.0)
    assert max(s["masters"][2] for s in st.values()) == 13
    assert min(s["comb"] for s in st.values()) == 24 and max(s["comb"] for s in st.values()) == 15180
    for s in st.values():
        assert s["calls_rg"] < s["calls_enum"]


def test_in_sekunden_ist_die_zeilenerzeugung_nicht_ueberall_schneller():
    """Gegenbeispiel zur Aussage „schneller“: Zeiten stehen in der Datei (Messung des Erzeugerrechners), hier nur als Zählung der Datei."""
    st = M.rowgen_stats(T["rowgen"])
    langsamer = [key for key, s in st.items() if s["sec_rg"] > s["sec_enum"]]
    assert len(langsamer) == 5
    assert all(key[3] <= 2 for key in langsamer)             # nur bei h ≤ 2 (kleine Aufzählung)


@pytest.mark.parametrize("fam,mode,k,h", [("grid4S", "verz", 2, 2), ("hubS", "entf", 2, 3)])
def test_zeile_der_zeilenerzeugung_im_raster_hat_bekannte_form(fam, mode, k, h):
    rows = [r for r in M.rows_of(T["rowgen"]) if (r["fam"], r["mode"], r["k"], r["h"]) == (fam, mode, k, h)]
    assert len(rows) == 12 and all(r["enum"] == r["rowgen"] for r in rows)

"""Die eingefrorenen Tabellen: Aufbau, Zählungen gegen den Messplan und Nachrechnen einer Stichprobe (ganze Zahlen, plattformfest).

Das vollständige Nachrechnen leistet `python tools/hga_make_tables.py --check` (Stichprobe je Zelle) und `--check --full` (alles, Minuten)."""

import json
from pathlib import Path

import hga_constants as C
import hga_measure as M

ROOT = Path(__file__).resolve().parent.parent
T = json.loads((ROOT / "hga_tables.json").read_text(encoding="utf-8"))
INT_COLS_SKIP = {"rowgen": ("sec_rg", "sec_enum")}


def test_aufbau_spalten_und_zeilenlaengen():
    for name, cols in (("regeln", M.REGELN_COLS), ("budget", M.BUDGET_COLS), ("hc", M.HC_COLS), ("rowgen", M.ROWGEN_COLS)):
        assert T[name]["cols"] == cols
        assert all(len(r) == len(cols) for r in T[name]["rows"])
        assert T["meta"][name]["rows"] == len(T[name]["rows"])


def test_datei_ist_sortiert_lf_und_ohne_nan():
    raw = (ROOT / "hga_tables.json").read_bytes()
    assert b"\r" not in raw and b"NaN" not in raw and b"Infinity" not in raw
    assert json.dumps(json.loads(raw), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" == raw.decode("utf-8")


def test_zahl_der_zeilen_folgt_dem_messplan():
    n_regeln = sum(sets * n * len(hs) for fam, sets, n, modes in M.REGELN_PLAN for hs in modes.values())
    n_rows = len(T["regeln"]["rows"])
    assert n_rows <= n_regeln and T["meta"]["regeln"]["jobs"] == n_regeln         # Zeilen entfallen nur, wo Entfernung k > λ − 1 verlangt
    assert T["meta"]["hc"]["jobs"] == len(C.HC_OPTIONS) * M.HC_N == len(T["hc"]["rows"])
    assert T["meta"]["rowgen"]["jobs"] == len(M.ROWGEN_PLAN) * 2 * M.ROWGEN_N == 264 == len(T["rowgen"]["rows"])


def test_instanzseeds_ueberlappen_nicht_zwischen_rastern_und_familien():
    seen = {}
    for raster in M.RASTER_ID:
        for fam, fid in M.FAM_ID.items():
            for set_no in range(4):
                for idx in (0, 59):
                    s = M.instance_seed(raster, fid, set_no, idx)
                    assert s not in seen, (raster, fam, set_no, idx, seen[s])
                    seen[s] = (raster, fam, set_no, idx)


def _same(a, b, skip):
    return all(x == y for i, (x, y) in enumerate(zip(a, b)) if i not in skip)


def test_stichprobe_rechnet_dieselben_ganzen_zahlen_neu():
    skip_rg = {M.ROWGEN_COLS.index(c) for c in INT_COLS_SKIP["rowgen"]}
    by = lambda name, w: {tuple(r[:w]): r for r in T[name]["rows"]}
    hc, budget, regeln, rowgen = by("hc", 2), by("budget", 4), by("regeln", 6), by("rowgen", 5)
    for hcv, idx in ((0, 0), (3, 1), (8, 2)):
        assert M.hc_row(hcv, idx) == hc[(hcv, idx)]
    for fam, mode, k, hmax, idx in (("grid4S", "verz", 2, 4, 0), ("grid4S", "entf", 1, 3, 3), ("grid5S", "verz", 2, 4, 1)):
        assert M.budget_row(fam, mode, k, hmax, idx) == budget[(fam, mode, k, idx)]
    for fam, mode, k, h, s, idx in (("grid4S", "verz", 2, 2, 0, 0), ("grid4S", "entf", 3, 3, 1, 5), ("hubS", "verz", 2, 2, 0, 3), ("grid4E", "verz", 2, 1, 1, 7)):
        assert M.regeln_row(fam, mode, k, h, s, idx) == regeln[(fam, mode, k, h, s, idx)]
    for fam, mode, k, h, idx in (("grid4S", "verz", 2, 2, 0), ("hubS", "entf", 2, 3, 4)):
        assert _same(M.rowgen_row(fam, mode, k, h, idx), rowgen[(fam, mode, k, h, idx)], skip_rg)


def test_eine_verfaelschte_zeile_wird_beim_nachrechnen_entdeckt():
    row = list(T["hc"]["rows"][5])
    gespeichert = list(row)
    row[2] += 1                                                         # L* ohne Härtung um 1 verfälscht
    assert M.hc_row(row[0], row[1]) != row and M.hc_row(row[0], row[1]) == gespeichert

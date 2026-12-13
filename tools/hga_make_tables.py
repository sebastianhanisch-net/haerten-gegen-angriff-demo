"""Erzeuger der eingefrorenen Tabellen `hga_tables.json` (Raster "regeln", "budget", "hc", "rowgen"; Pläne und Seeds in `hga_measure.py`).

Aufruf (im Demo-Ordner, ohne Argument zu starten ist harmlos: es zeigt nur diese Hilfe):
  python tools/hga_make_tables.py --build regeln|budget|hc|rowgen|alle   rechnet das Raster neu und schreibt es in hga_tables.json (Minuten)
  python tools/hga_make_tables.py --check                                rechnet eine Stichprobe jeder Zelle nach (je Zelle die ersten Instanzen)
                                                                         und vergleicht sie mit der Datei: ganze Zahlen, plattformfest
  python tools/hga_make_tables.py --check --full                         rechnet alles nach (so lange wie --build)

Alle gespeicherten Werte sind ganze Zahlen aus SplitMix64 (ohne `math.log`/`math.cos`); nur die Zeiten der Spalten sec_rg und sec_enum sind Messungen dieses
Rechners und werden beim Prüfen nicht verglichen. Die Zeiten sind Verteilungen über Instanzen, kein Testgegenstand."""

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import hga_measure as M  # noqa: E402

TABLES = ROOT / "hga_tables.json"
CHECK_N = 2          # Stichprobe: so viele Instanzen je Zelle (und Satz) rechnet --check nach


def _load():
    return json.loads(TABLES.read_text(encoding="utf-8")) if TABLES.exists() else {}


def _save(data):
    TABLES.write_text(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def _jobs_regeln(limit=None):
    for fam, sets, n, plan in M.REGELN_PLAN:
        for mode, cells in plan.items():
            for k, h in cells:
                for s in range(sets):
                    for idx in range(limit or n):
                        yield (fam, mode, k, h, s, idx)


def _jobs_budget(limit=None):
    for fam, n, plan in M.BUDGET_PLAN:
        for mode in ("verz", "entf"):
            for k, hmax in plan.items():
                for idx in range(limit or n):
                    yield (fam, mode, k, hmax, idx)


def _jobs_hc(limit=None):
    for hc in M.HC_VALUES:
        for idx in range(limit or M.HC_N):
            yield (hc, idx)


def _jobs_rowgen(limit=None):
    for mode in ("verz", "entf"):
        for fam, k, h in M.ROWGEN_PLAN:
            for idx in range(limit or M.ROWGEN_N):
                yield (fam, mode, k, h, idx)


RASTER = {
    "regeln": (M.REGELN_COLS, _jobs_regeln, M.regeln_row),
    "budget": (M.BUDGET_COLS, _jobs_budget, M.budget_row),
    "hc": (M.HC_COLS, _jobs_hc, M.hc_row),
    "rowgen": (M.ROWGEN_COLS, _jobs_rowgen, M.rowgen_row),
}
# Spalten, die nicht verglichen werden (Zeiten dieses Rechners)
SKIP_COLS = {"rowgen": {"sec_rg", "sec_enum"}}


def build(name):
    cols, jobs, fn = RASTER[name]
    rows, t0 = [], time.time()
    todo = list(jobs())
    for i, job in enumerate(todo):
        row = fn(*job)
        if row is not None:
            rows.append(row)
        if (i + 1) % 200 == 0:
            print(f"{name}: {i + 1}/{len(todo)} nach {time.time() - t0:.0f} s", flush=True)
    data = _load()
    data[name] = {"cols": cols, "rows": rows}
    data.setdefault("meta", {})[name] = {"jobs": len(todo), "rows": len(rows)}
    _save(data)
    print(f"{name}: {len(rows)} Zeilen aus {len(todo)} Aufträgen in {time.time() - t0:.0f} s geschrieben", flush=True)


def check(name, full):
    cols, jobs, fn = RASTER[name]
    data = _load()
    if name not in data:
        print(f"{name}: nicht in {TABLES.name}")
        return 1
    skip = {cols.index(c) for c in SKIP_COLS.get(name, ())}
    todo = list(jobs(None if full else CHECK_N))
    # Schlüssel: die ersten Spalten bis zum Instanzindex (budget: fam, mode, k, idx steht schon so in der Zeile)
    width = {"regeln": 6, "budget": 4, "hc": 2, "rowgen": 5}[name]
    jobkey = {"regeln": lambda j: tuple(j[:6]), "budget": lambda j: (j[0], j[1], j[2], j[4]), "hc": lambda j: tuple(j[:2]), "rowgen": lambda j: tuple(j[:5])}[name]
    by_key = {tuple(r[:width]): r for r in data[name]["rows"]}
    bad = checked = 0
    for job in todo:
        row = fn(*job)
        key = jobkey(job)
        old = by_key.get(key)
        if row is None:
            if old is not None:
                bad += 1
                print(f"{name} {key}: gespeichert, aber nicht mehr erlaubt")
            continue
        checked += 1
        if old is None:
            bad += 1
            print(f"{name} {key}: fehlt in der Datei")
            continue
        for i, (a, b) in enumerate(zip(row, old)):
            if i in skip:
                continue
            if a != b:
                bad += 1
                print(f"{name} {key}: Spalte {cols[i]}: neu {a} gegen gespeichert {b}")
                break
    print(f"{name}: {checked} Zeilen nachgerechnet, {bad} Abweichungen")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", choices=list(RASTER) + ["alle"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--only", choices=list(RASTER))
    args = ap.parse_args()
    if args.build:
        for name in (list(RASTER) if args.build == "alle" else [args.build]):
            build(name)
        return 0
    if args.check:
        rc = 0
        for name in ([args.only] if args.only else list(RASTER)):
            rc |= check(name, args.full)
        return rc
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Das Lehrnetz mit drei Wegen: alle Zahlen des Handbeispiels als Text (`handbeispiel_ausgabe.txt`).

  python tools/hga_handbeispiel.py          schreibt die Datei neu
  python tools/hga_handbeispiel.py --check  vergleicht die Datei mit einer frischen Rechnung (Exitcode 1 bei Abweichung)

`tests/test_handbeispiel.py` rechnet dieselben Zahlen von Hand nach; die Datei belegt die Rechnung als lesbare Ausgabe."""

import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import hga_graph as G  # noqa: E402
import hga_harden as Hd  # noqa: E402
import hga_rowgen as RG  # noqa: E402

OUT = ROOT / "handbeispiel_ausgabe.txt"
INF = float("inf")


def _f(x):
    return "∞" if x == INF else f"{x:g}"


def lines():
    net, delay = G.make_three_ways(), [10] * 6
    out = ["Lehrnetz mit drei Wegen: s = 0, t = 4; Weg 1 = Kanten 0, 1 (2 + 2), Weg 2 = Kanten 2, 3 (2 + 2), Weg 3 = Kanten 4, 5 (3 + 3); Verzögerung 10 je Kante"]
    out.append("L0 (ohne Angriff): " + _f(Hd.base_values(net, None)[0]))
    for mode in ("verz", "entf"):
        out.append(f"L* ohne Härtung, {mode}, k = 0 bis 3: " + ", ".join(_f(Hd.Ctx(net, mode, delay, k).lstar(())[0]) for k in range(4)))
    ctx = Hd.Ctx(net, "verz", delay, 2)
    out.append("verz, k = 2, Einzelhärtungen e = 0 bis 5: L* = " + ", ".join(_f(ctx.lstar((e,))[0]) for e in range(6)))
    pairs = {H: ctx.lstar(H)[0] for H in itertools.combinations(range(6), 2)}
    out.append("verz, k = 2, 15 Härtungspaare: L* = 4 für " + ", ".join(str(H) for H, v in pairs.items() if v == 4) + f"; L* = 6 für {sum(1 for v in pairs.values() if v == 6)} Paare")
    out.append("verz, k = 2, Gewinn des Optimums für h = 0 bis 4: " + ", ".join(_f(6 - Hd.enum_optimum(Hd.Ctx(net, 'verz', delay, 2), h)[0]) for h in range(5)))
    bc = Hd.edge_betweenness(net)
    out.append("Betweenness je Kante: " + ", ".join(str(b) for b in bc))
    ctxe = Hd.Ctx(net, "entf", delay, 3)
    out.append("entf, k = 3 (verletzt k ≤ λ − 1 absichtlich), Optimum h = 1 bis 3: " + ", ".join(_f(Hd.enum_optimum(ctxe, h)[0]) for h in (1, 2, 3)))
    out.append("entf, k = 3, h = 2: endlich für " + str(sum(1 for H in itertools.combinations(range(6), 2) if ctxe.lstar(H)[0] != INF)) + " von 15 Paaren; Zeilenerzeugung h = 2: " + _f(RG.row_generation(Hd.Ctx(net, "entf", delay, 3), 2).value))
    for hc in (0, 1, 3):
        c = Hd.Ctx(net, "verz", delay, 2, hc=hc)
        out.append(f"HC = {hc}: L* nach Einzelhärtung e = 0 bis 5: " + ", ".join(_f(c.lstar((e,))[0]) for e in range(6)) + f"; ganzer Weg 1 gehärtet: {_f(c.lstar((0, 1))[0])}")
    return out


def main():
    text = "\n".join(lines()) + "\n"
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("handbeispiel_ausgabe.txt stimmt" if ok else "handbeispiel_ausgabe.txt weicht ab")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())

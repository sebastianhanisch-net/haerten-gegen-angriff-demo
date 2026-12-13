"""Das Lehrnetz mit drei Wegen, von Hand gerechnet (DEMO-PLAYBOOK §1b: Mini-Instanz je Einheit).

s = 0 hat drei Wege zu t = 4: Weg 1 (Kanten 0, 1; 2 + 2), Weg 2 (Kanten 2, 3; 2 + 2), Weg 3 (Kanten 4, 5; 3 + 3). Verzögerung 10 je Kante, L0 = 4.
Handrechnung k = 2 (Verzögerung): Die Störung verzögert je eine Kante von Weg 1 und Weg 2 (beide werden 14), Weg 3 bleibt 6: L* = 6.
Zwei Kanten desselben Weges zu verzögern wäre schlechter (der andere Weg bleibt bei 4)."""

import itertools
from fractions import Fraction

import pytest

import hga_attack as T
import hga_harden as Hd
from oracles import INF, full_attack

P1, P2 = (0, 1), (2, 3)


def lstar(net, delay, k, mode, H=(), hc=0):
    return Hd.Ctx(net, mode, delay, k, hc).lstar(H)[0]


def test_laenge_ohne_angriff_und_angriff_ohne_haertung(drei):
    net, delay = drei
    assert T.shortest_path(net, net.cost, [0] * net.mall, bytearray(net.mall))[0] == 4
    for mode, expected in (("verz", {0: 4, 1: 4, 2: 6, 3: 14}), ("entf", {0: 4, 1: 4, 2: 6, 3: INF})):
        for k, v in expected.items():
            assert lstar(net, delay, k, mode) == v, (mode, k)
            assert full_attack(net, k, mode, delay) == v, (mode, k, "Zweitverfahren")


def test_plateau_bei_k_2(drei):
    net, delay = drei
    for H in itertools.combinations(range(6), 1):
        assert lstar(net, delay, 2, "verz", H) == 6
    pairs = {H: lstar(net, delay, 2, "verz", H) for H in itertools.combinations(range(6), 2)}
    assert len(pairs) == 15
    assert [H for H, v in pairs.items() if v == 4] == [P1, P2]      # genau die beiden ganz gehärteten Wege
    assert sum(1 for v in pairs.values() if v == 6) == 13
    gains = [6 - Hd.enum_optimum(Hd.Ctx(net, "verz", delay, 2), h)[0] for h in range(5)]
    assert gains == [0, 0, 2, 2, 2]


def test_k_3_verzoegerung_und_entfernung(drei):
    net, delay = drei
    for H in itertools.combinations(range(6), 1):
        assert lstar(net, delay, 3, "verz", H) == 14
        assert lstar(net, delay, 3, "entf", H) == INF
    for mode, bad in (("verz", 14), ("entf", INF)):
        vals = [lstar(net, delay, 3, mode, H) for H in itertools.combinations(range(6), 2)]
        assert (vals.count(4), vals.count(6), vals.count(bad)) == (2, 1, 12), mode


def test_betweenness_vierer_gleichstand(drei):
    net, _ = drei
    bc = Hd.edge_betweenness(net)
    assert bc == [Fraction(5, 2)] * 4 + [Fraction(2)] * 2
    pairs = list(itertools.combinations([0, 1, 2, 3], 2))
    ergebnis = [lstar(net, [10] * 6, 2, "verz", H) for H in pairs]
    assert (ergebnis.count(4), ergebnis.count(6)) == (2, 4)         # 2 von 6 gleichberechtigten Paaren decken einen ganzen Weg


def test_gier_erster_schritt_gleichstand_und_vier_von_sechs_anfangswahlen(drei):
    net, delay = drei
    ctx = Hd.Ctx(net, "verz", delay, 2)
    assert all(ctx.lstar((e,))[0] == 6 for e in range(6))          # erster Schritt: Gleichstand aller 6 Kanten
    erreicht = 0
    for first in range(6):
        second = {e: ctx.lstar((first, e))[0] for e in range(6) if e != first}
        best = min(second.values())
        if best == 4:
            erreicht += 1
            assert sum(1 for v in second.values() if v == best) == 1
        else:
            assert best == 6 and sum(1 for v in second.values() if v == best) == 5
    assert erreicht == 4
    # die Regel selbst: für jeden Zufalls-Seed 4 oder 6, und beides kommt vor
    werte = {ctx.lstar(Hd.rule_G(net, ctx, 2, seed))[0] for seed in range(40)}
    assert werte == {4, 6}


def test_haertungskosten_hc_3_alle_einzelhaertungen_schaden(drei):
    net, delay = drei
    eine = {e: lstar(net, delay, 2, "verz", (e,), hc=3) for e in range(6)}
    assert eine == {0: 7, 1: 7, 2: 7, 3: 7, 4: 9, 5: 9}
    assert all(v > 6 for v in eine.values())
    ctx = Hd.Ctx(net, "verz", delay, 2, hc=3)
    assert Hd.enum_optimum(ctx, None, sizes=[0, 1])[0] == 6         # das Optimum (Größe 0 oder 1) härtet nichts
    assert lstar(net, delay, 2, "verz", P1, hc=3) == 10 and lstar(net, delay, 2, "verz", P1, hc=1) == 6
    assert lstar(net, delay, 2, "verz", P1, hc=0) == 4
    for e in range(6):
        assert eine[e] == full_attack(net, 2, "verz", delay, {e}, hc=3)


def test_ausgabedatei_des_handbeispiels_ist_aktuell():
    """`handbeispiel_ausgabe.txt` (Erzeuger tools/hga_handbeispiel.py) gleicht einer frischen Rechnung, und die Zahlen stehen oben in diesem Test von Hand."""
    import runpy
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    erzeuger = runpy.run_path(str(root / "tools" / "hga_handbeispiel.py"))
    assert (root / "handbeispiel_ausgabe.txt").read_text(encoding="utf-8") == "\n".join(erzeuger["lines"]()) + "\n"


@pytest.mark.parametrize("k", [1, 2, 3])
def test_zusammenhang_drei(k, drei):
    from hga_graph import edge_connectivity

    assert edge_connectivity(drei[0]) == 3

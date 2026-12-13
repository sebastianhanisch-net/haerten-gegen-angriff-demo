"""Orakel: der exakte Angriff (Verzweigung auf Kanten eines kürzesten Weges, Dijkstra) gegen die Vollaufzählung aller Angriffsmengen mit Bellman-Ford.

Zweiter Rechenweg: `oracles.full_attack` zählt ALLE Mengen mit höchstens k nicht gehärteten Straßen auf, ohne Verzweigungsregel und ohne Dijkstra.
Fehlerfinder: Die absichtlich falsche Verzweigung (nur die erste neue Wegkante) muss auf einem erheblichen Teil der Instanzen abweichen, sonst prüft der Test nichts."""

import pytest

import hga_attack as T
import hga_harden as Hd
from hga_graph import edge_connectivity
from hga_rng import SplitMix64
from oracles import full_attack, mini_instances, nx_connectivity

INSTANCES = mini_instances(24)


def _forbidden_sets(net, seed):
    rng = SplitMix64(seed)
    pool = list(range(net.m))
    rng.shuffle(pool)
    return [frozenset(), frozenset(pool[:2]), frozenset(pool[2:5])]


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_verzweigung_gleich_vollaufzaehlung(mode):
    geprueft = 0
    for i, (net, delay) in enumerate(INSTANCES):
        lam = nx_connectivity(net)
        assert edge_connectivity(net) == lam, "eigener Max-Flow gegen networkx"
        kmax = 3 if mode == "verz" else min(3, lam - 1)
        for k in range(1, kmax + 1):
            for forb in _forbidden_sets(net, 77 + i):
                got = T.attack(net, k, mode, delay, forb)[0]
                assert got == full_attack(net, k, mode, delay, forb), (i, mode, k, sorted(forb))
                geprueft += 1
    assert geprueft >= 100


def test_gehaertete_kanten_mit_normalbetriebskosten_gleich_vollaufzaehlung():
    for i, (net, delay) in enumerate(INSTANCES[:12]):
        for H in ((), (0,), (1, 2)):
            ctx = Hd.Ctx(net, "verz", delay, 2, hc=3)
            assert ctx.lstar(H)[0] == full_attack(net, 2, "verz", delay, H, hc=3), (i, H)


def test_angriff_trennt_bei_entfernung_ab_zusammenhang():
    for net, delay in INSTANCES[:12]:
        lam = nx_connectivity(net)
        assert T.attack(net, lam - 1, "entf", delay)[0] < float("inf")        # k <= lambda - 1: nie getrennt (Menger)
        if lam <= 6:
            assert T.attack(net, lam, "entf", delay)[0] == float("inf")      # lambda Kanten trennen


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_fehlerfinder_falsche_verzweigung_weicht_ab(mode):
    abweichungen, gesamt = 0, 0
    for net, delay in INSTANCES:
        gesamt += 1
        if T.attack(net, 2, mode, delay, broken=True)[0] != T.attack(net, 2, mode, delay)[0]:
            abweichungen += 1
        # und die falsche Fassung ist nie besser als die richtige (sie sucht nur in einem Teil des Raums)
        assert T.attack(net, 2, mode, delay, broken=True)[0] <= T.attack(net, 2, mode, delay)[0]
    erwartet = {"verz": 8, "entf": 6}          # gemessen an diesen 24 festen Netzen (Plan: 2 von 24, Gegenlesen C7)
    assert abweichungen >= erwartet[mode], f"die absichtlich falsche Verzweigung weicht nur in {abweichungen} von {gesamt} Fällen ab"


def test_optimale_angriffsmengen_sind_wirklich_optimal():
    for net, delay in INSTANCES[:12]:
        L, _, opts = T.attack(net, 2, "verz", delay, collect=True)
        assert opts
        for X in opts:
            assert len(X) <= 2
            assert full_attack(net, 0, "verz", delay) <= L
            extra = {e: delay[e] for e in X}
            from oracles import bellman_ford

            assert bellman_ford(net, net.cost, extra, set()) == L

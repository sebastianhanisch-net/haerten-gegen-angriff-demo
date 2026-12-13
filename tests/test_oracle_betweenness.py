"""Orakel: die exakte Betweenness (Brüche) gegen networkx und gegen die Handzählung am Lehrnetz; Gleichstände hängen nur vom Zufalls-Seed ab."""

from fractions import Fraction

import networkx as nx
import pytest

import hga_harden as Hd
from hga_graph import Net, make_grid, make_hub
from hga_rng import SplitMix64


def _nx_betweenness(net):
    g = nx.Graph()
    for e in range(net.m):
        u, v = net.edges[e]
        g.add_edge(u, v, weight=net.cost[e])
    bc = nx.edge_betweenness_centrality(g, weight="weight", normalized=False)
    return [bc.get(net.edges[e], bc.get((net.edges[e][1], net.edges[e][0]))) for e in range(net.m)]


def test_handzaehlung_lehrnetz(drei):
    net, _ = drei
    assert Hd.edge_betweenness(net) == [Fraction(5, 2)] * 4 + [Fraction(2)] * 2


@pytest.mark.parametrize("seed", range(12))
def test_gleich_networkx_auf_zufallsnetzen(seed):
    rng = SplitMix64(31_000 + seed)
    net = [make_grid(3, 4, rng), make_grid(4, 4, rng), make_hub(rng)][seed % 3]
    ours = Hd.edge_betweenness(net)
    theirs = _nx_betweenness(net)
    assert [float(x) for x in ours] == pytest.approx(theirs, rel=1e-9, abs=1e-9)


def _permutiert(net, delay, perm):
    """Dasselbe Netz mit anderer Kantenreihenfolge: neue Kante i ist alte Kante perm[i] (Super-Kanten bleiben hinten)."""
    order = list(perm) + list(range(net.m, net.mall))
    edges = [net.edges[e] for e in order]
    cost = [net.cost[e] for e in order]
    return Net(net.n, edges, cost, net.s, net.t, net.m, net.name), [delay[e] for e in perm], order


def test_gleichstaende_haengen_nur_vom_zufalls_seed_ab_nicht_von_der_kantenreihenfolge():
    """Regel B, S, G: dieselben Endpunkte werden gehärtet, wenn man die Kanten umnummeriert (Permutationstest)."""
    from hga_graph import make_instance

    for fam in ("grid4S", "hubS"):
        for seed in (101, 102, 103):
            net, delay = make_instance(fam, seed, "mild")
            rng = SplitMix64(seed)
            perm = list(range(net.m))
            rng.shuffle(perm)
            net2, delay2, order = _permutiert(net, delay, perm)
            ctx1, ctx2 = Hd.Ctx(net, "verz", delay, 2), Hd.Ctx(net2, "verz", delay2, 2)
            r1, r2 = Hd.all_rules(net, ctx1, 2, 77), Hd.all_rules(net2, ctx2, 2, 77)
            for name in "BSAG":
                ends1 = sorted(net.edges[e] for e in r1["H"][name])
                ends2 = sorted(net2.edges[e] for e in r2["H"][name])
                assert ends1 == ends2, (fam, seed, name)
            assert r1["L"] == r2["L"] and r1["tieB"] == r2["tieB"]


def test_anderer_zufalls_seed_aendert_den_gleichstandsbruch():
    """Zweiter Zufalls-Seed: im Lehrnetz mit Vierer-Gleichstand wählt Regel B nicht immer dieselben zwei Kanten."""
    from hga_graph import make_three_ways

    net = make_three_ways()
    bc = Hd.edge_betweenness(net)
    gewaehlt = {tuple(sorted(Hd.rule_B(net, bc, 2, s)[0])) for s in range(30)}
    assert len(gewaehlt) >= 3 and all(set(g) <= {0, 1, 2, 3} for g in gewaehlt)

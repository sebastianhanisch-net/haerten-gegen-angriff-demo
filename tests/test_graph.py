"""Netze: Familien mit Kantenzahl und Kostenspannweite (wie in README und App angegeben), Zusammenhang, Determinismus; Kopier-Test des Zufallsgenerators."""

import hashlib
from pathlib import Path

import pytest

import hga_constants as C
import hga_graph as G
from oracles import nx_connectivity

ROOT = Path(__file__).resolve().parent.parent
RNG_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"        # hga_rng.py = Kopie der Vorlage rng_splitmix64_exact.py, unverändert
TEMPLATE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_zufallsgenerator_ist_die_unveraenderte_kopie_der_vorlage():
    data = (ROOT / "hga_rng.py").read_bytes()
    assert hashlib.sha256(data).hexdigest() == RNG_SHA256
    if TEMPLATE.exists():                                                  # im Portfolio-Ordner zusätzlich gegen die Quelle
        assert data == TEMPLATE.read_bytes()


def test_splitmix64_bekannte_werte():
    """Die ersten Ausgaben von SplitMix64 mit Zufalls-Seed 0 (Referenzwerte aus der Veröffentlichung des Verfahrens)."""
    from hga_rng import SplitMix64

    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(2)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4]


@pytest.mark.parametrize("family", list(C.FAMILY_INFO))
def test_familie_hat_die_angegebene_kantenzahl_und_kostenspannweite(family):
    _, m, _ = C.FAMILY_INFO[family]
    for seed in range(1, 25):
        net, delay = G.make_instance(family, seed, "mild")
        assert net.m == m and len(delay) == m
        costs = net.cost[: net.m]
        if family.startswith("grid"):
            assert 1 <= min(costs) and max(costs) <= 10
        elif family.startswith("hub"):
            assert 1 <= min(costs) and max(costs) <= 10
            hubhub = [net.cost[e] for e in range(net.m) if net.edges[e][1] < 4]
            assert len(hubhub) == 6 and all(1 <= c <= 3 for c in hubhub)
        else:
            assert costs == [2, 2, 2, 2, 3, 3]
        assert all(c == 0 for c in net.cost[net.m:])                        # Terminal-Kanten haben Länge 0


def test_kantenzahlen_der_familien_in_worten():
    assert C.FAMILY_INFO["grid4S"][1] == 24 and C.FAMILY_INFO["grid5S"][1] == 40 and C.FAMILY_INFO["hubS"][1] == 46 and C.FAMILY_INFO["drei"][1] == 6


def test_verzoegerungsregime():
    for seed in range(1, 15):
        _, mild = G.make_instance("grid4S", seed, "mild")
        _, stark = G.make_instance("grid4S", seed, "stark")
        assert all(1 <= d <= 10 for d in mild) and all(10 <= d <= 40 for d in stark)
    assert G.make_instance("drei", 1, "stark")[1] == [10] * 6


def test_gleiche_eingabe_gleiche_instanz_anderer_seed_andere_instanz():
    a, da = G.make_instance("hubS", 5, "mild")
    b, db = G.make_instance("hubS", 5, "mild")
    c, dc = G.make_instance("hubS", 6, "mild")
    assert (a.edges, a.cost, da) == (b.edges, b.cost, db)
    assert (a.edges, a.cost, da) != (c.edges, c.cost, dc)


@pytest.mark.parametrize("family", ["grid4S", "grid4E", "grid5S", "hubS", "hubE", "drei"])
def test_eigener_max_flow_gleich_networkx(family):
    for seed in range(1, 10):
        net, _ = G.make_instance(family, seed, "mild")
        assert G.edge_connectivity(net) == nx_connectivity(net)


def test_zusammenhang_der_super_terminal_netze():
    """Gitter mit Super-Terminals: λ = Zahl der Zeilen (je Zeile eine Kante der ersten Spalte ... mindestens die Mindestgrad-Grenze); darum ist k ≤ 3 stets ≤ λ − 1."""
    for fam in ("grid4S", "grid5S", "hubS"):
        for seed in range(1, 30):
            net, _ = G.make_instance(fam, seed, "mild")
            assert G.edge_connectivity(net) >= 4


def test_nachbarlisten_sind_sortiert_und_kanten_normiert():
    net, _ = G.make_instance("hubS", 3, "mild")
    for u in range(net.n):
        assert net.adj[u] == sorted(net.adj[u])
    assert all(u < v for u, v in net.edges)


def test_positionen_fuer_alle_knoten():
    for fam in C.FAMILY_INFO:
        net, _ = G.make_instance(fam, 1, "mild")
        assert len(net.pos) == net.n

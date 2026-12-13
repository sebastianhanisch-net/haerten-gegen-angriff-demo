"""Orakel: das Optimum der Härtung (Aufzählung aller Härtungsmengen mit exaktem Angriff) gegen Härtung x Angriff vollständig mit Bellman-Ford.

Dazu die Regeln: keine Regel ist besser als das Optimum, die Zufalls-Regel R im Mittel auch nicht, und die Werte der Regeln stimmen mit der Vollaufzählung überein."""

import itertools

import pytest

import hga_harden as Hd
from oracles import full_attack, full_optimum, mini_instances, nx_connectivity

INSTANCES = mini_instances(16, seed0=5_100_000)


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_optimum_gleich_haertung_mal_angriff_vollstaendig(mode):
    geprueft = 0
    for i, (net, delay) in enumerate(INSTANCES):
        lam = nx_connectivity(net)
        for k, h in ((1, 1), (2, 1), (1, 2), (2, 2)):
            if mode == "entf" and k > lam - 1:
                continue
            ctx = Hd.Ctx(net, mode, delay, k)
            assert Hd.enum_optimum(ctx, h)[0] == full_optimum(net, k, mode, delay, h), (i, mode, k, h)
            geprueft += 1
    assert geprueft >= 50


def test_optimum_mit_haertungskosten_gleich_vollaufzaehlung():
    for i, (net, delay) in enumerate(INSTANCES[:8]):
        for hc in (1, 3, 8):
            ctx = Hd.Ctx(net, "verz", delay, 2, hc=hc)
            assert Hd.enum_optimum(ctx, None, sizes=[0, 1])[0] == full_optimum(net, 2, "verz", delay, None, hc=hc, sizes=[0, 1]), (i, hc)


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_keine_regel_ist_besser_als_das_optimum_und_werte_stimmen(mode):
    for i, (net, delay) in enumerate(INSTANCES):
        lam = nx_connectivity(net)
        k, h = 2, 2
        if mode == "entf" and k > lam - 1:
            continue
        ctx = Hd.Ctx(net, mode, delay, k)
        opt = Hd.enum_optimum(ctx, h)[0]
        r = Hd.all_rules(net, ctx, h, 9000 + i)
        for name in "BSAG":
            H = r["H"][name]
            assert len(set(H)) == h and all(0 <= e < net.m for e in H), (name, H)
            assert r["L"][name] == full_attack(net, k, mode, delay, H), (i, name)   # Wert der Regel gegen die Vollaufzählung
            assert r["L"][name] >= opt, (i, name)
        assert r["L"]["R"] >= opt
        assert r["Lnone"] >= opt >= r["L0"]


def test_gewinn_der_haertung_ist_nie_negativ_bei_kostenlosem_haerten():
    """Härten ohne Mehrkosten kann den besten Angriff nur schwächen: L*(H) <= L*(leer) für jede Menge H (nicht nur die gefundenen)."""
    for net, delay in INSTANCES[:8]:
        ctx = Hd.Ctx(net, "verz", delay, 2)
        leer = ctx.lstar(())[0]
        for H in itertools.combinations(range(net.m), 2):
            assert ctx.lstar(H)[0] <= leer

"""Orakel: die Zeilenerzeugung (Master-MILP, HiGHS) gegen die Aufzählung aller Härtungsmengen.

Status 0 des MILP ist kein Beweis; geprüft wird deshalb der Wert gegen die Aufzählung (die Aufzählung ihrerseits ist in `test_oracle_dad.py` gegen
Härtung x Angriff mit Bellman-Ford geprüft), die Schranken theta <= Optimum <= L*(H) und die Behandlung anderer Status."""

import pytest

import hga_harden as Hd
import hga_rowgen as RG
from oracles import mini_instances, nx_connectivity

INSTANCES = mini_instances(20, seed0=5_200_000)


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_wert_gleich_aufzaehlung_auf_kleinen_instanzen(mode):
    geprueft = 0
    for i, (net, delay) in enumerate(INSTANCES):
        lam = nx_connectivity(net)
        for k, h in ((1, 1), (2, 1), (2, 2), (2, 3), (3, 2)):
            if mode == "entf" and k > lam - 1:
                continue
            ctx = Hd.Ctx(net, mode, delay, k)
            enum_value = Hd.enum_optimum(ctx, h)[0]
            rg = RG.row_generation(Hd.Ctx(net, mode, delay, k), h)
            assert rg.value == enum_value, (i, mode, k, h)
            assert len(rg.H) <= h
            assert ctx.lstar(rg.H)[0] == enum_value                      # die gefundene Härtung erreicht das Optimum
            theta, L, _ = rg.rounds[-1]
            assert theta <= enum_value + 1e-6 and enum_value <= L and theta == pytest.approx(L)
            # in jeder Runde ist theta eine untere Schranke und wächst nie
            thetas = [t for t, _, _ in rg.rounds]
            assert all(b >= a - 1e-6 for a, b in zip(thetas, thetas[1:]))
            assert all(t <= enum_value + 1e-6 for t in thetas)
            geprueft += 1
    assert geprueft >= 60


def test_wert_gleich_aufzaehlung_auf_dem_gitter_4x4_beide_arten():
    from hga_graph import make_instance

    for seed in range(40, 52):
        net, delay = make_instance("grid4S", seed, "mild" if seed % 2 == 0 else "stark")
        for mode in ("verz", "entf"):
            for k, h in ((2, 1), (2, 2), (3, 2)):
                ctx = Hd.Ctx(net, mode, delay, k)
                assert RG.row_generation(Hd.Ctx(net, mode, delay, k), h).value == Hd.enum_optimum(ctx, h)[0], (seed, mode, k, h)


def test_ein_anderer_status_als_0_bricht_ab_und_liefert_nie_einen_wert(monkeypatch):
    net, delay = INSTANCES[0]

    class Res:
        status, x, message = 1, None, "Zeitgrenze ohne Lösung"

    monkeypatch.setattr(RG, "milp", lambda *a, **kw: Res())
    with pytest.raises(RG.RowGenError):
        RG.row_generation(Hd.Ctx(net, "verz", delay, 2), 2)

    class Res2:
        status, x, message = 1, [0.0], "Zeitgrenze mit Lösung"

    monkeypatch.setattr(RG, "milp", lambda *a, **kw: Res2())
    with pytest.raises(RG.RowGenError):
        RG.row_generation(Hd.Ctx(net, "verz", delay, 2), 2)


def test_milp_wird_mit_mip_rel_gap_null_aufgerufen(monkeypatch):
    seen = {}
    real = RG.milp

    def spy(*a, **kw):
        seen.update(kw.get("options", {}))
        return real(*a, **kw)

    monkeypatch.setattr(RG, "milp", spy)
    net, delay = INSTANCES[0]
    RG.row_generation(Hd.Ctx(net, "verz", delay, 1), 1)
    assert seen.get("mip_rel_gap") == 0


def test_lehrnetz_zeilenerzeugung(drei):
    net, delay = drei
    assert RG.row_generation(Hd.Ctx(net, "verz", delay, 2), 2).value == 4
    assert RG.row_generation(Hd.Ctx(net, "verz", delay, 2), 1).value == 6
    assert RG.row_generation(Hd.Ctx(net, "entf", delay, 3), 2).value == 4
    unendlich = RG.row_generation(Hd.Ctx(net, "entf", delay, 3), 1)
    assert unendlich.value == float("inf")                                # mit einer gehärteten Kante trennt k = 3 = λ weiterhin (Handbeispiel)
    assert Hd.enum_optimum(Hd.Ctx(net, "entf", delay, 3), 1)[0] == float("inf")

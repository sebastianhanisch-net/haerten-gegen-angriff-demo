"""Eigenschaften, die aus der Definition folgen (nicht aus dem Code): Monotonie, Schwelle h = p, Menger, und der Satz
„Gewinn von H > 0 genau dann, wenn H jeden besten Angriff trifft“ (Gegenlesen B3), geprüft an der Vollaufzählung."""

import itertools

import pytest

import hga_attack as T
import hga_harden as Hd
from oracles import bellman_ford, full_attack, mini_instances, nx_connectivity

INSTANCES = mini_instances(16, seed0=5_300_000)


def _all_attack_values(net, k, mode, delay):
    """Wert jeder Angriffsmenge mit höchstens k Straßen (Bellman-Ford): {frozenset: Länge}."""
    vals = {}
    for kk in range(k + 1):
        for X in itertools.combinations(range(net.m), kk):
            if mode == "verz":
                vals[frozenset(X)] = bellman_ford(net, net.cost, {e: delay[e] for e in X}, set())
            else:
                vals[frozenset(X)] = bellman_ford(net, net.cost, {}, set(X))
    return vals


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_gewinn_groesser_null_genau_dann_wenn_die_haertung_jeden_besten_angriff_trifft(mode):
    zaehler = {"gewinn": 0, "kein_gewinn": 0}
    for i, (net, delay) in enumerate(INSTANCES[:12]):
        lam = nx_connectivity(net)
        k = 2
        if mode == "entf" and k > lam - 1:
            continue
        vals = _all_attack_values(net, k, mode, delay)
        best = max(vals.values())
        optimal = [X for X, v in vals.items() if v == best]
        ctx = Hd.Ctx(net, mode, delay, k)
        assert ctx.lstar(())[0] == best
        for h in (1, 2):
            for H in itertools.combinations(range(net.m), h):
                trifft_alle = all(set(H) & X for X in optimal)
                gewinn = best - ctx.lstar(H)[0]
                assert (gewinn > 0) == trifft_alle, (i, mode, H)
                zaehler["gewinn" if gewinn > 0 else "kein_gewinn"] += 1
    assert zaehler["gewinn"] > 20 and zaehler["kein_gewinn"] > 20      # beide Seiten der Äquivalenz kommen vor


@pytest.mark.parametrize("mode", ["verz", "entf"])
def test_ganzer_kuerzester_weg_gehaertet_gibt_keinen_schaden(mode):
    """Schwelle h = p: Wer alle Straßen eines kürzesten Weges härtet, behält ihn. L* = L0 für jedes k (aus der Definition)."""
    for net, delay in INSTANCES:
        L0, path0, p = Hd.base_values(net, None)
        lam = nx_connectivity(net)
        for k in range(1, (3 if mode == "verz" else min(3, lam - 1)) + 1):
            assert Hd.Ctx(net, mode, delay, k).lstar(path0)[0] == L0
            assert full_attack(net, k, mode, delay, path0) == L0
        assert p == len(path0)


def test_ein_budget_mehr_hilft_nie_aber_manchmal_strikt():
    strikt = 0
    for net, delay in INSTANCES:
        ctx = Hd.Ctx(net, "verz", delay, 2)
        opt = [Hd.enum_optimum(ctx, h)[0] for h in range(0, 4)]
        assert all(b <= a for a, b in zip(opt, opt[1:]))
        strikt += sum(1 for a, b in zip(opt, opt[1:]) if b < a)
    assert strikt >= 5


def test_gehaertete_obermenge_ist_nie_schlechter():
    for net, delay in INSTANCES[:8]:
        for mode in ("verz", "entf"):
            ctx = Hd.Ctx(net, mode, delay, 2)
            for H in itertools.combinations(range(net.m), 1):
                for e in range(net.m):
                    if e not in H:
                        assert ctx.lstar(H + (e,))[0] <= ctx.lstar(H)[0]


def test_menger_k_kleiner_zusammenhang_trennt_nie():
    for net, delay in INSTANCES:
        lam = nx_connectivity(net)
        assert T.attack(net, lam - 1, "entf", delay)[0] != float("inf")
        assert full_attack(net, lam - 1, "entf", delay) != float("inf")


def test_keine_regel_hat_negativen_gewinn_bei_kostenlosem_haerten():
    for i, (net, delay) in enumerate(INSTANCES):
        ctx = Hd.Ctx(net, "verz", delay, 2)
        r = Hd.all_rules(net, ctx, 2, 4000 + i)
        for nm in "BSAG":
            assert r["L"][nm] <= r["Lnone"]
        assert r["L"]["R"] <= r["Lnone"]


def test_regeln_dasselbe_ergebnis_bei_gleichem_zufalls_seed_und_anderes_bei_anderem():
    net, delay = INSTANCES[0]
    ctx = Hd.Ctx(net, "verz", delay, 2)
    a, b = Hd.all_rules(net, ctx, 2, 11), Hd.all_rules(net, Hd.Ctx(net, "verz", delay, 2), 2, 11)
    assert a == b
    from hga_graph import make_three_ways

    drei = make_three_ways()                                       # Vierer-Gleichstand der Betweenness: nur der Zufalls-Seed entscheidet
    bc = Hd.edge_betweenness(drei)
    verschieden = {tuple(sorted(Hd.rule_B(drei, bc, 2, s)[0])) for s in range(40)}
    assert len(verschieden) > 1


def test_zweig_jede_regel_weicht_irgendwo_von_den_anderen_ab():
    """Kein toter Zweig (DEMO-PLAYBOOK §0): Auf einem Satz von Instanzen unterscheidet sich jede Regel von jeder anderen und vom Optimum auf mindestens einer Instanz."""
    from hga_graph import make_instance

    paare = {(a, b): 0 for a, b in itertools.combinations(("B", "S", "A", "G", "opt"), 2)}
    for seed in range(60):
        net, delay = make_instance("grid4S", 800 + seed, "mild" if seed % 2 == 0 else "stark")
        ctx = Hd.Ctx(net, "verz", delay, 2)
        r = Hd.all_rules(net, ctx, 2, seed)
        L = dict(r["L"])
        L["opt"] = Hd.enum_optimum(ctx, 2)[0]
        for (a, b) in paare:
            if L[a] != L[b]:
                paare[(a, b)] += 1
    nie = [p for p, c in paare.items() if c == 0]
    assert not nie, f"diese Regelpaare unterscheiden sich nie: {nie}"

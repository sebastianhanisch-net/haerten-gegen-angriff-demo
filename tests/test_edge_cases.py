"""Randfälle: h = 0, h = m, k = 0, k = λ, Gleichstände, entartete Netze (DEMO-PLAYBOOK §12, Regel 1)."""

import pytest

import hga_attack as T
import hga_evaluation as ev
import hga_graph as G
import hga_harden as Hd
import hga_rowgen as RG

INF = float("inf")


def test_h_null_aendert_nichts(drei):
    net, delay = drei
    ctx = Hd.Ctx(net, "verz", delay, 2)
    r = Hd.all_rules(net, ctx, 0, 5)
    assert r["H"] == {"B": [], "S": [], "A": [], "G": []}
    assert all(r["L"][nm] == r["Lnone"] for nm in "BSAG")
    assert Hd.enum_optimum(ctx, 0)[0] == r["Lnone"]
    assert RG.row_generation(Hd.Ctx(net, "verz", delay, 2), 0).value == r["Lnone"]


def test_h_gleich_m_haertet_alles_und_der_schaden_ist_weg(drei):
    net, delay = drei
    for mode in ("verz", "entf"):
        ctx = Hd.Ctx(net, mode, delay, 3)
        assert ctx.lstar(tuple(range(net.m)))[0] == 4          # alles unangreifbar: L* = L0
        assert RG.row_generation(Hd.Ctx(net, mode, delay, 3), net.m).value == 4


def test_k_null_ist_die_laenge_ohne_angriff(drei):
    net, delay = drei
    assert T.attack(net, 0, "verz", delay)[0] == 4
    assert T.attack(net, 0, "entf", delay)[0] == 4


def test_k_gleich_zusammenhang_trennt_und_wird_als_unendlich_gemeldet(drei):
    net, delay = drei
    L, X, _ = T.attack(net, 3, "entf", delay)
    assert L == INF and len(X) == 3
    kind, text = ev.verdict_instance(ev.analyse(ev.Settings("drei", "entf", "mild", 3, 1, 1)))
    assert "∞" in text and kind == "warning"
    kind, text = ev.verdict_instance(ev.analyse(ev.Settings("drei", "entf", "mild", 3, 2, 1)))
    assert kind == "success" and "endlich" in text


def test_alle_kanten_verboten_der_angriff_ist_wirkungslos(drei):
    net, delay = drei
    assert T.attack(net, 3, "verz", delay, forbidden=frozenset(range(6)))[0] == 4


def test_getrenntes_netz_gibt_unendlich_ohne_absturz():
    net = G.Net(4, [(0, 1), (2, 3)], [1, 1], 0, 3, 2)
    assert T.shortest_path(net, net.cost, [0, 0], bytearray(2))[0] == INF
    assert T.attack(net, 1, "verz", [5, 5])[0] == INF


def test_effektives_k_bei_entfernung_ist_hoechstens_lambda_minus_eins():
    assert ev.effective_k("grid4E", "entf", 3, 2) == 1
    assert ev.effective_k("grid4E", "verz", 3, 2) == 3          # Verzögerung trennt nie
    assert ev.effective_k("drei", "entf", 3, 3) == 3            # Lehrfall
    assert ev.effective_k("grid4S", "entf", 3, 4) == 3


def test_gleichstand_der_betweenness_ergebnis_haengt_nur_vom_seed(drei):
    net, delay = drei
    bc = Hd.edge_betweenness(net)
    erster = Hd.rule_B(net, bc, 2, 3)
    assert Hd.rule_B(net, bc, 2, 3) == erster
    # Rang h und h + 1 gleich (Vierer-Gleichstand, h = 2): tieB meldet es
    assert erster[2] is True
    assert Hd.rule_B(net, bc, 4, 3)[2] is False       # Rang 4 (5/2) und Rang 5 (2) sind verschieden


def test_regel_s_und_a_fuellen_mit_b_auf_wenn_der_weg_zu_kurz_ist(drei):
    net, delay = drei
    ctx = Hd.Ctx(net, "verz", delay, 2)
    r = Hd.all_rules(net, ctx, 4, 7)       # der kürzeste Weg hat p = 2 Straßen, es werden aber 4 Kanten gehärtet
    assert len(set(r["H"]["S"])) == 4 and len(set(r["H"]["A"])) == 4


def test_zufallsnetze_sind_zusammenhaengend_und_haben_die_angegebene_kantenzahl():
    for fam, (_, m, _) in __import__("hga_constants").FAMILY_INFO.items():
        net, delay = G.make_instance(fam, 99, "stark")
        assert net.m == m and len(delay) == m
        assert T.shortest_path(net, net.cost, [0] * net.mall, bytearray(net.mall))[0] < INF


def test_unbekannte_familie_wirft_keyerror():
    with pytest.raises(KeyError):
        G.make_instance("gibt-es-nicht", 1)

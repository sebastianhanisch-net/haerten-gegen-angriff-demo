"""Unabhängige Rechenwege für die Orakel-Tests: Bellman-Ford statt Dijkstra, Vollaufzählung aller Angriffsmengen, networkx.

Nichts hier benutzt `hga_attack`, `hga_harden` oder `hga_rowgen`; nur die Netzstruktur (`net.edges`, `net.cost`, `net.s`, `net.t`, `net.m`) wird gelesen."""

import itertools

import networkx as nx

from hga_graph import Net
from hga_rng import SplitMix64

INF = float("inf")


def bellman_ford(net, cost, extra, removed):
    """Kürzeste Weglänge von s nach t (Bellman-Ford über alle Kanten in beide Richtungen); INF, wenn getrennt."""
    d = [INF] * net.n
    d[net.s] = 0
    for _ in range(net.n):
        changed = False
        for e, (u, v) in enumerate(net.edges):
            if e in removed:
                continue
            w = cost[e] + extra.get(e, 0)
            if d[u] + w < d[v]:
                d[v], changed = d[u] + w, True
            if d[v] + w < d[u]:
                d[u], changed = d[v] + w, True
        if not changed:
            break
    return d[net.t]


def full_attack(net, k, mode, delay, hardened=(), hc=0):
    """Bester Angriff durch Aufzählung ALLER Angriffsmengen mit höchstens k nicht gehärteten Straßen (kein Verzweigen, kein Dijkstra)."""
    hardened = set(hardened)
    cost = [net.cost[e] + (hc if e in hardened else 0) for e in range(net.mall)]
    free = [e for e in range(net.m) if e not in hardened]
    best = -1
    for kk in range(k + 1):
        for X in itertools.combinations(free, kk):
            if mode == "verz":
                length = bellman_ford(net, cost, {e: delay[e] for e in X}, set())
            else:
                length = bellman_ford(net, cost, {}, set(X))
            best = max(best, length)
    return best


def full_optimum(net, k, mode, delay, h, hc=0, sizes=None):
    """Optimum der Härtung durch Aufzählung aller Härtungsmengen x aller Angriffsmengen."""
    best = None
    for hs in (sizes if sizes is not None else [h]):
        for H in itertools.combinations(range(net.m), hs):
            length = full_attack(net, k, mode, delay, H, hc)
            if best is None or length < best:
                best = length
    return best


def nx_connectivity(net):
    g = nx.DiGraph()
    for i, (u, v) in enumerate(net.edges):
        cap = 1 if i < net.m else 10**6
        g.add_edge(u, v, capacity=cap)
        g.add_edge(v, u, capacity=cap)
    return int(nx.maximum_flow_value(g, net.s, net.t))


def small_hub(rng: SplitMix64) -> Net:
    """Kleines Hub-Netz mit Super-Terminals für die Prüfung: 2 Hubs, 6 Speichen, zwei Speichen-Speichen-Kanten (eigene Bauart, nicht der Generator der Demo)."""
    hubs, spokes = 2, 6
    n = hubs + spokes
    edges, cost = [(0, 1)], [1 + rng.below(3)]
    for sp_ in range(spokes):
        for h in (0, 1):
            edges.append((h, hubs + sp_))
            cost.append(3 + rng.below(8))
    edges += [(2, 3), (4, 5)]
    cost += [2 + rng.below(9), 2 + rng.below(9)]
    m = len(edges)
    S, T = n, n + 1
    for x in (2, 3, 4):
        edges.append((x, S))
        cost.append(0)
    for x in (5, 6, 7):
        edges.append((x, T))
        cost.append(0)
    return Net(n + 2, edges, cost, S, T, m, "hub-klein")


def mini_instances(count: int, seed0: int = 5_000_000):
    """Kleine Instanzen (3x3-, 2x4-, 3x4-Gitter und das kleine Hub-Netz, alle mit Super-Terminals) mit milden und starken Verzögerungen, feste Zufalls-Seeds."""
    import hga_graph as G

    out = []
    for i in range(count):
        rng = SplitMix64(seed0 + i)
        kind = i % 4
        if kind == 0:
            net = G.make_grid(3, 3, rng, "super")
        elif kind == 1:
            net = G.make_grid(2, 4, rng, "super")
        elif kind == 2:
            net = small_hub(rng)
        else:
            net = G.make_grid(3, 4, rng, "super")
        lo, hi = (1, 10) if (i // 4) % 2 == 0 else (10, 40)
        delay = [G.randint(rng, lo, hi) for _ in range(net.m)]
        out.append((net, delay))
    return out

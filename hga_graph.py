"""Netze der Demo: Gitter, Hub-Netz und das Lehrnetz mit drei Wegen, jeweils mit Super-Quelle und -Senke oder mit Terminals in den Ecken.

Eine Kante ist `(u, v)` mit `u < v`. Die Kanten `0 .. m-1` sind Straßen (sperrbar und härtbar), die Kanten `m ..` sind Super-Terminal-Kanten
(Länge 0, unsperrbar). Die Nachbarlisten sind nach (Nachbarknoten, Kante) sortiert: Ergebnisse hängen so nie von der Reihenfolge ab, in der die
Kanten angelegt wurden. Zufall nur über `SplitMix64` aus `hga_rng.py`, der eigenen Kopie der Vorlage."""

from collections import deque

import hga_constants as C
from hga_rng import SplitMix64


def randint(rng: SplitMix64, lo: int, hi: int) -> int:
    """Ganzzahl in lo..hi (beide inklusive)."""
    return lo + rng.below(hi - lo + 1)


def sample(rng: SplitMix64, items, k: int) -> list:
    """k verschiedene Elemente, zufällige Reihenfolge (Mischen und Abschneiden)."""
    items = list(items)
    rng.shuffle(items)
    return items[:k]


class Net:
    """Ein Netz. `edges[e] = (u, v)` mit u < v, `cost[e]` ganzzahlig, `s` und `t` sind Quelle und Senke, `m` die Zahl der Straßen."""

    def __init__(self, n, edges, cost, s, t, m, name="", pos=None):
        self.n = n
        self.edges = [(min(u, v), max(u, v)) for u, v in edges]
        self.cost = list(cost)
        self.s, self.t, self.m, self.name = s, t, m, name
        self.mall = len(self.edges)
        self.pos = pos
        adj = [[] for _ in range(n)]
        for e, (u, v) in enumerate(self.edges):
            adj[u].append((v, e))
            adj[v].append((u, e))
        self.adj = [sorted(a) for a in adj]
        assert len(self.edges) == len(self.cost) and len({*self.edges}) == len(self.edges), "doppelte Kante"

    def canonical(self) -> list[int]:
        """Kanten 0..m-1 in der Reihenfolge ihrer Endpunkte (u, v): die Reihenfolge, nach der Zufallswerte vergeben werden."""
        return sorted(range(self.m), key=lambda e: self.edges[e])


def _grid_edges(r: int, c: int) -> list[tuple[int, int]]:
    edges = []
    for i in range(r):
        for j in range(c):
            u = i * c + j
            if j + 1 < c:
                edges.append((u, u + 1))
            if i + 1 < r:
                edges.append((u, u + c))
    return edges


def make_grid(r: int, c: int, rng: SplitMix64, terminals: str = "super") -> Net:
    """Gitter r x c, Kosten 1..10. terminals "super": Super-Quelle links, Super-Senke rechts (je r Kanten der Länge 0); "ecken": s oben links, t unten rechts."""
    edges = _grid_edges(r, c)
    cost = [randint(rng, 1, C.COST_MAX) for _ in edges]
    m, n = len(edges), r * c
    pos = [(float(j), float(-i)) for i in range(r) for j in range(c)]
    if terminals == "ecken":
        return Net(n, edges, cost, 0, n - 1, m, f"Gitter {r}x{c}, Ecken", pos)
    S, T = n, n + 1
    for i in range(r):
        edges.append((S, i * c))
        cost.append(0)
    for i in range(r):
        edges.append((T, i * c + c - 1))
        cost.append(0)
    pos += [(-1.2, -(r - 1) / 2), (c - 1 + 1.2, -(r - 1) / 2)]
    return Net(n + 2, edges, cost, S, T, m, f"Gitter {r}x{c}, Super-Terminals", pos)


def _hub_base(rng: SplitMix64, hubs: int = 4, spokes: int = 16, extra: int = 8):
    n = hubs + spokes
    edges, cost, seen = [], [], set()

    def add(u, v, lo, hi):
        a, b = min(u, v), max(u, v)
        if a == b or (a, b) in seen:
            return False
        seen.add((a, b))
        edges.append((a, b))
        cost.append(randint(rng, lo, hi))
        return True

    for i in range(hubs):
        for j in range(i + 1, hubs):
            add(i, j, 1, 3)
    attach = []
    for sp_ in range(spokes):
        hs = sample(rng, range(hubs), 2)
        attach.append(set(hs))
        for h in hs:
            add(hubs + sp_, h, 3, 10)
    cnt = 0
    while cnt < extra:
        u, v = hubs + rng.below(spokes), hubs + rng.below(spokes)
        if add(u, v, 2, 10):
            cnt += 1
    return n, edges, cost, attach


def _hub_positions(hubs: int = 4, spokes: int = 16):
    import math

    inner = [(-0.9, 0.9), (0.9, 0.9), (0.9, -0.9), (-0.9, -0.9)]
    pos = list(inner[:hubs])
    for i in range(spokes):
        ang = 2 * math.pi * i / spokes + math.pi / spokes
        pos.append((3.2 * math.cos(ang), 3.2 * math.sin(ang)))
    return [(round(x, 6), round(y, 6)) for x, y in pos]


def make_hub(rng: SplitMix64, terminals: str = "super") -> Net:
    """Hub-Netz: 4 Hubs (alle untereinander verbunden, Kosten 1..3), 16 Speichen mit je 2 Hubs (3..10), 8 Speichen-Speichen-Kanten (2..10): 46 Kanten.
    "super": Super-Quelle an 4, Super-Senke an 4 weiteren Speichen; "ecken": zwei Speichen ohne gemeinsamen Hub."""
    n, edges, cost, attach = _hub_base(rng)
    m = len(edges)
    pos = _hub_positions()
    if terminals == "ecken":
        a = b = 0
        for _ in range(1000):
            a, b = rng.below(16), rng.below(16)
            if a != b and not (attach[a] & attach[b]):
                break
        return Net(n, edges, cost, 4 + a, 4 + b, m, "Hub-Netz, Ecken", pos)
    sp8 = sample(rng, range(16), 8)
    S, T = n, n + 1
    for x in sp8[:4]:
        edges.append((S, 4 + x))
        cost.append(0)
    for x in sp8[4:]:
        edges.append((T, 4 + x))
        cost.append(0)
    return Net(n + 2, edges, cost, S, T, m, "Hub-Netz, Super-Terminals", pos + [(-5.0, 0.0), (5.0, 0.0)])


def make_three_ways() -> Net:
    """Lehrnetz: drei kantendisjunkte Wege s-a-t (2+2), s-b-t (2+2), s-c-t (3+3). Kanten 0,1 = Weg 1, 2,3 = Weg 2, 4,5 = Weg 3."""
    edges = [(0, 1), (1, 4), (0, 2), (2, 4), (0, 3), (3, 4)]
    cost = [2, 2, 2, 2, 3, 3]
    pos = [(0.0, 0.0), (1.0, 1.0), (1.0, 0.0), (1.0, -1.0), (2.0, 0.0)]
    return Net(5, edges, cost, 0, 4, 6, "Drei Wege (Lehrbeispiel)", pos)


FAMILIES = {
    "grid4S": ("Gitter 4×4, Super-Terminals", lambda rng: make_grid(4, 4, rng, "super")),
    "grid4E": ("Gitter 4×4, Ecken", lambda rng: make_grid(4, 4, rng, "ecken")),
    "grid5S": ("Gitter 5×5, Super-Terminals", lambda rng: make_grid(5, 5, rng, "super")),
    "grid5E": ("Gitter 5×5, Ecken", lambda rng: make_grid(5, 5, rng, "ecken")),
    "hubS": ("Hub-Netz, Super-Terminals", lambda rng: make_hub(rng, "super")),
    "hubE": ("Hub-Netz, Ecken", lambda rng: make_hub(rng, "ecken")),
    "drei": ("Drei Wege (Lehrbeispiel)", lambda rng: make_three_ways()),
}


def make_instance(family: str, seed: int, regime: str = "mild"):
    """Netz und Verzögerungen einer Instanz, deterministisch aus (Familie, Zufalls-Seed, Regime). regime "mild": 1..10, "stark": 10..40.
    Das Lehrnetz ist fest: Verzögerung 10 je Kante, der Zufalls-Seed spielt dort keine Rolle."""
    rng = SplitMix64(seed)
    net = FAMILIES[family][1](rng)
    if family == "drei":
        return net, [10] * net.m
    lo, hi = (1, 10) if regime == "mild" else (10, 40)
    return net, [randint(rng, lo, hi) for _ in range(net.m)]


def edge_connectivity(net: Net) -> int:
    """Kleinste Zahl sperrbarer Kanten, deren Entfernung s und t trennt (Max-Flow mit Kapazität 1 je Straße, Super-Terminal-Kanten unendlich)."""
    big = 10**6
    cap = {}
    for e, (u, v) in enumerate(net.edges):
        c = 1 if e < net.m else big
        cap[(u, v)] = cap.get((u, v), 0) + c
        cap[(v, u)] = cap.get((v, u), 0) + c
    nbr = [[] for _ in range(net.n)]
    for (u, v) in cap:
        nbr[u].append(v)
    flow = 0
    while True:
        prev = {net.s: None}
        q = deque([net.s])
        while q and net.t not in prev:
            u = q.popleft()
            for v in nbr[u]:
                if v not in prev and cap[(u, v)] > 0:
                    prev[v] = u
                    q.append(v)
        if net.t not in prev:
            return flow
        path, x = [], net.t
        while prev[x] is not None:
            path.append((prev[x], x))
            x = prev[x]
        push = min(cap[a] for a in path)
        for (u, v) in path:
            cap[(u, v)] -= push
            cap[(v, u)] += push
        flow += push
        if flow >= big:
            return flow

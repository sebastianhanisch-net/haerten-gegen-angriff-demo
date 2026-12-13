"""Der Verteidiger: Härtungsregeln und das Optimum durch Aufzählung.

Der Verteidiger härtet h Kanten (unangreifbar; im Normalfall kostenlos, optional mit Mehrkosten `hc` je gehärteter Kante), danach greift die
Störung bis zu k nicht gehärtete Kanten an, und der Verkehr fährt den kürzesten Weg. Zielgröße ist L*(H), die Weglänge nach dem besten Angriff.

Regeln (Gleichstände immer nach Zufalls-Seed gebrochen; die Zufallswerte werden in der Reihenfolge der Endpunkte vergeben, nie nach Kantennummer):
  B  höchste globale gewichtete Betweenness (nicht auf s-t zugeschnitten: ein bewusst schwacher Vergleichsgegner)
  S  Wegkanten (kürzester Weg ohne Angriff) mit dem größten Einzelschaden
  A  Kanten eines besten Angriffs ohne Härtung (unter den gefundenen inklusionsminimalen optimalen Mengen eine nach Zufalls-Seed)
  G  gierig: Kante für Kante, jeweils die mit dem kleinsten L*, exakt bewertet
  R  zufällig (Mittel über `C.RANDOM_REPEATS` Härtungen)
Optimum: Aufzählung aller C(m, h) Härtungsmengen mit exaktem Angriff."""

import heapq
import itertools
from fractions import Fraction

import hga_attack as T
import hga_constants as C
from hga_rng import SplitMix64


class Ctx:
    """Merkt L*(H) je Härtungsmenge. `hc`: Mehrkosten einer gehärteten Kante im Normalbetrieb (0: kostenlos)."""

    def __init__(self, net, mode, delay, k, hc=0):
        self.net, self.mode, self.delay, self.k, self.hc = net, mode, delay, k, hc
        self.cache = {}
        self.counter = [0]

    def lstar(self, H, collect=False):
        """(L*, bester Angriff, optimale Mengen) für die Härtungsmenge H."""
        key = (frozenset(H), collect)
        if key not in self.cache:
            cost = self.net.cost
            if self.hc and H:
                cost = list(cost)
                for e in H:
                    cost[e] += self.hc
            self.cache[key] = T.attack(self.net, self.k, self.mode, self.delay, frozenset(H), cost, self.counter, collect)
        return self.cache[key]


def edge_betweenness(net):
    """Globale gewichtete Kantenbetweenness (jedes ungeordnete Knotenpaar einmal) auf den Straßen, exakt in Brüchen (Brandes mit Dijkstra)."""
    n, m = net.n, net.m
    nbr = [[] for _ in range(n)]
    for e in range(m):
        u, v = net.edges[e]
        nbr[u].append((v, e))
        nbr[v].append((u, e))
    bc = [Fraction(0)] * m
    for s in range(n):
        dist = [None] * n
        sigma = [0] * n
        preds = [[] for _ in range(n)]
        done = [False] * n
        order = []
        dist[s], sigma[s] = 0, 1
        heap = [(0, s)]
        while heap:
            d, u = heapq.heappop(heap)
            if done[u]:
                continue
            done[u] = True
            order.append(u)
            for v, e in nbr[u]:
                nd = d + net.cost[e]
                if dist[v] is None or nd < dist[v]:
                    dist[v], sigma[v], preds[v] = nd, sigma[u], [(u, e)]
                    heapq.heappush(heap, (nd, v))
                elif nd == dist[v] and not done[v]:
                    sigma[v] += sigma[u]
                    preds[v].append((u, e))
        delta = [Fraction(0)] * n
        for w in reversed(order):
            for v, e in preds[w]:
                c = Fraction(sigma[v], sigma[w]) * (1 + delta[w])
                bc[e] += c
                delta[v] += c
    return [x / 2 for x in bc]


def tiebreak(net, seed):
    """Zufallswert je Straße; vergeben in der Reihenfolge der Endpunkte (kanonisch), damit das Ergebnis nur vom Zufalls-Seed abhängt."""
    rng = SplitMix64(seed)
    r = [0.0] * net.m
    for e in net.canonical():
        r[e] = rng.random()
    return r


def order_by_betweenness(net, bc, seed):
    r = tiebreak(net, seed)
    return sorted(range(net.m), key=lambda e: (-bc[e], r[e]))


def rule_B(net, bc, h, seed):
    """Regel B: Härtungsmenge, Rangliste und ob Rang h und h+1 gleiche Betweenness haben (Gleichstand an der Schnittstelle)."""
    order = order_by_betweenness(net, bc, seed)
    tie = h < net.m and h >= 1 and bc[order[h - 1]] == bc[order[h]]
    return order[:h], order, bool(tie)


def _fill(H, order, h):
    H = list(H)
    for e in order:
        if len(H) >= h:
            break
        if e not in H:
            H.append(e)
    return H[:h]


def rule_S(net, ctx, h, seed, order_b, L0, path0):
    """Regel S: unter den Straßen des kürzesten Weges ohne Angriff die mit dem größten Einzelschaden; reicht der Weg nicht, wird mit B aufgefüllt."""
    r = tiebreak(net, seed)
    dmg = {e: T.single_damage(net, ctx.mode, ctx.delay, e, net.cost, L0) for e in path0}
    order = sorted(path0, key=lambda e: (-dmg[e], r[e]))
    return _fill(order[:h], order_b, h)


def rule_A(net, ctx, h, seed, order_b, L0):
    """Regel A: ein bester Angriff ohne Härtung (inklusionsminimal, Auswahl nach Zufalls-Seed), davon die h Kanten mit dem größten Einzelschaden.
    Rückgabe (Härtungsmenge, Zahl der gefundenen inklusionsminimalen optimalen Angriffsmengen)."""
    _, _, opts = ctx.lstar((), collect=True)
    rank = {e: i for i, e in enumerate(net.canonical())}
    cand = sorted(T.minimal_sets(opts), key=lambda X: tuple(sorted(rank[e] for e in X)))
    rng = SplitMix64(seed)
    X = list(cand[rng.below(len(cand))])
    r = tiebreak(net, seed + 4)
    dmg = {e: T.single_damage(net, ctx.mode, ctx.delay, e, net.cost, L0) for e in X}
    X.sort(key=lambda e: (-dmg[e], r[e]))
    return _fill(X[:h], order_b, h), len(cand)


def rule_G(net, ctx, h, seed):
    """Regel G: h Schritte; in jedem die Kante, nach der L* am kleinsten ist (Gleichstände: Auswahl nach Zufalls-Seed unter den Kanten in kanonischer Reihenfolge)."""
    rng = SplitMix64(seed)
    rank = {e: i for i, e in enumerate(net.canonical())}
    H = []
    for _ in range(h):
        vals = [(ctx.lstar(H + [e])[0], e) for e in range(net.m) if e not in H]
        best = min(v for v, _ in vals)
        tied = sorted((e for v, e in vals if v == best), key=lambda e: rank[e])
        H.append(tied[rng.below(len(tied))])
    return H


def rule_R(net, ctx, h, seed, repeats=C.RANDOM_REPEATS):
    """Regel R: Mittel von L* über `repeats` zufällige Härtungsmengen (Summe und Mittel)."""
    rng = SplitMix64(seed)
    canon = net.canonical()
    total = 0
    for _ in range(repeats):
        pool = list(canon)
        rng.shuffle(pool)
        total += ctx.lstar(pool[:h])[0]
    return total, total / repeats


def enum_optimum(ctx, h, sizes=None):
    """Optimum durch Aufzählung aller Härtungsmengen der Größe h (oder der Größen in `sizes`). Rückgabe (L*, Zahl der optimalen Mengen, eine optimale Menge)."""
    best, nbest, bestH = None, 0, None
    for hs in (sizes if sizes is not None else [h]):
        for H in itertools.combinations(range(ctx.net.m), hs):
            L = ctx.lstar(H)[0]
            if best is None or L < best:
                best, nbest, bestH = L, 1, H
            elif L == best:
                nbest += 1
    return best, nbest, bestH


def base_values(net, ctx):
    """L0 (ohne Angriff), kürzester Weg ohne Angriff (nur Straßen) und p = Zahl seiner Straßen."""
    L0, P0 = T.shortest_path(net, net.cost, [0] * net.mall, bytearray(net.mall))
    path0 = [e for e in P0 if e < net.m]
    return L0, path0, len(path0)


def all_rules(net, ctx, h, seed):
    """Alle Regeln B, S, A, G, R für eine Instanz. Rückgabe ein Dict mit den Härtungsmengen und L* je Regel sowie Kennzahlen der Instanz.
    Das Optimum gehört nicht dazu (Aufzählung oder Zeilenerzeugung, je nach Aufruf)."""
    L0, path0, p = base_values(net, ctx)
    bc = edge_betweenness(net)
    HB, order_b, tie = rule_B(net, bc, h, seed + 7)
    HS = rule_S(net, ctx, h, seed + 11, order_b, L0, path0)
    HA, n_attack = rule_A(net, ctx, h, seed + 13, order_b, L0)
    HG = rule_G(net, ctx, h, seed + 19)
    r_sum, r_mean = rule_R(net, ctx, h, seed + 23)
    Lnone, Xnone, _ = ctx.lstar(())
    return {
        "L0": L0, "p": p, "Lnone": Lnone, "Xnone": Xnone, "tieB": int(tie), "n_attack": n_attack,
        "H": {"B": HB, "S": HS, "A": HA, "G": HG},
        "L": {"B": ctx.lstar(HB)[0], "S": ctx.lstar(HS)[0], "A": ctx.lstar(HA)[0], "G": ctx.lstar(HG)[0], "R": r_mean},
        "Rsum": r_sum,
    }

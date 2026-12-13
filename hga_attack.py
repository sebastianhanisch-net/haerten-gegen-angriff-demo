"""Der Angreifer (Störung): kürzester Weg und exakter Angriff durch Verzweigung auf den Kanten eines kürzesten Weges.

Aufgabe der Störung: höchstens k nicht gehärtete Straßen angreifen, so dass der kürzeste Weg von s nach t möglichst lang wird
("verz": die Kante wird um `delay[e]` länger, "entf": die Kante fällt weg). Wegen der Verzweigung nur auf Kanten eines aktuell kürzesten
Weges ist der Angriff exakt: Eine Kante, die auf keinem aktuell kürzesten Weg liegt, ändert den Wert nicht, ein Angriff ohne sie hat denselben
Wert. Die Nachbarlisten sind sortiert, die Wege hängen daher nicht von der Reihenfolge ab, in der die Kanten angelegt wurden."""

import heapq

INF = float("inf")


def shortest_path(net, cost, extra, removed):
    """Dijkstra von s nach t. Kantenlänge `cost[e] + extra[e]`, Kanten mit `removed[e]` fehlen. Rückgabe (Länge, Kanten-Indizes von s nach t); (INF, []) wenn getrennt."""
    dist = [INF] * net.n
    pred = [-1] * net.n
    dist[net.s] = 0
    heap = [(0, net.s)]
    adj = net.adj
    t = net.t
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        if u == t:
            break
        for v, e in adj[u]:
            if removed[e]:
                continue
            nd = d + cost[e] + extra[e]
            if nd < dist[v]:
                dist[v] = nd
                pred[v] = e
                heapq.heappush(heap, (nd, v))
    if dist[t] == INF:
        return INF, []
    path, x = [], t
    while x != net.s:
        e = pred[x]
        path.append(e)
        u, v = net.edges[e]
        x = u if v == x else v
    path.reverse()
    return dist[t], path


def attack(net, k, mode, delay, forbidden=frozenset(), cost=None, counter=None, collect=False, broken=False):
    """Exakter Angriff. `forbidden`: gehärtete (unangreifbare) Kanten; die Super-Terminal-Kanten sind immer unangreifbar.
    `cost`: Kantenkosten im Normalbetrieb (Standard `net.cost`). `counter`: Liste mit einem Zähler der Dijkstra-Läufe. `collect`: alle gefundenen
    optimalen Angriffsmengen sammeln. `broken=True`: absichtlich falsch (nur die erste neue Wegkante wird verzweigt), nur für den Fehlerfinder-Test.
    Rückgabe (L, X, optimale Mengen): L = Länge des kürzesten Weges nach dem besten Angriff (INF, wenn er trennt), X = ein bester Angriff."""
    assert mode in ("verz", "entf")
    cost = net.cost if cost is None else cost
    extra = [0] * net.mall
    removed = bytearray(net.mall)
    best = [-1, ()]
    opts = []
    base = set(forbidden) | set(range(net.m, net.mall))

    def rec(X, prot, depth):
        L, P = shortest_path(net, cost, extra, removed)
        if counter is not None:
            counter[0] += 1
        if L > best[0]:
            best[0], best[1] = L, tuple(X)
            opts[:] = [frozenset(X)]
        elif L == best[0] and collect:
            opts.append(frozenset(X))
        if depth == k or L == INF:
            return
        prot = set(prot)
        for e in P:
            if e in prot or extra[e] or removed[e]:  # verboten, oder schon Teil dieses Angriffs
                continue
            if mode == "verz":
                extra[e] = delay[e]
            else:
                removed[e] = 1
            X.append(e)
            rec(X, prot, depth + 1)
            X.pop()
            extra[e] = 0
            removed[e] = 0
            prot.add(e)
            if broken:
                break

    rec([], base, 0)
    return best[0], best[1], opts


def minimal_sets(sets):
    """Die inklusionsminimalen Mengen einer Familie, als sortierte Tupel in sortierter Reihenfolge."""
    allsets = set(sets)
    return sorted(tuple(sorted(o)) for o in allsets if not any(p < o for p in allsets))


def single_damage(net, mode, delay, e, cost, L0):
    """Wie viel länger der kürzeste Weg wird, wenn nur die Kante e angegriffen wird (INF, wenn sie trennt)."""
    extra = [0] * net.mall
    removed = bytearray(net.mall)
    if mode == "verz":
        extra[e] = delay[e]
    else:
        removed[e] = 1
    return shortest_path(net, cost, extra, removed)[0] - L0

"""Zeilenerzeugung (Row Generation) für das Optimum der Härtung, statt alle C(m, h) Mengen aufzuzählen.

Master (MILP, `scipy.optimize.milp`, HiGHS, `mip_rel_gap = 0`): minimiere theta über die Härtung z (binär, höchstens h Kanten) so, dass für jeden bisher
erzeugten Angriff X der Verkehr auf einem Weg höchstens theta kostet. Je Angriff X gibt es einen Weg als stetigen Fluss f (für binäres z ein
Min-Cost-Flow, also ganzzahlig und exakt): bei Entfernung darf eine angegriffene Kante nur benutzt werden, wenn sie gehärtet ist (f_e <= z_e), bei
Verzögerung wird die Verzögerung nur für nicht gehärtete Kanten gezahlt (Hilfsvariable y_e <= min(z_e, f_e)). Trennung: der exakte Angriff gegen die
Härtung des Masters. Ist L*(H) = theta, ist H optimal (theta ist eine untere Schranke für jedes H); sonst wird der gefundene Angriff als Zeile ergänzt.

Status 0 des MILP ist kein Beweis für sich: Der Beweis der Optimalität ist die Gleichheit L*(H) = theta mit theta <= Optimum <= L*(H); die Tests
vergleichen zusätzlich mit der Aufzählung. Jeder andere Status als 0 bricht mit `RowGenError` ab, nie mit einem stillen Wert."""

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

import hga_constants as C


class RowGenError(RuntimeError):
    """Das Master-MILP wurde nicht bis zum bewiesenen Optimum gelöst (Status, Zeitgrenze, Rundenbegrenzung)."""


@dataclass
class RowGenResult:
    value: float                     # L*(H) der gefundenen Härtung = theta am Ende
    H: tuple                         # gefundene Härtung
    masters: int                     # Zahl der Master-Aufrufe
    cuts: list = field(default_factory=list)      # erzeugte Angriffsmengen (Zeilen), in der Reihenfolge der Erzeugung
    rounds: list = field(default_factory=list)    # je Runde (theta, L*(H) der Master-Härtung, Härtung)


def _solve_master(net, h, mode, delay, cuts, time_limit):
    m, mall = net.m, net.mall
    nv = m + 1
    offs = []
    for X in cuts:
        offs.append(nv)
        nv += 2 * mall + (len(X) if mode == "verz" else 0)
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0

    def add(entries, lo_, hi_):
        nonlocal r
        for c, v in entries:
            rows.append(r)
            cols.append(c)
            vals.append(v)
        lo.append(lo_)
        hi.append(hi_)
        r += 1

    add([(e, 1.0) for e in range(m)], 0, h)
    for j, X in enumerate(cuts):
        o = offs[j]
        for v in range(net.n):
            ent = []
            for _, e in net.adj[v]:
                out_arc = 2 * e if net.edges[e][0] == v else 2 * e + 1
                in_arc = 2 * e + 1 if net.edges[e][0] == v else 2 * e
                ent.append((o + out_arc, 1.0))
                ent.append((o + in_arc, -1.0))
            rhs = 1.0 if v == net.s else (-1.0 if v == net.t else 0.0)
            add(ent, rhs, rhs)
        if mode == "verz":
            for i, e in enumerate(X):
                y = o + 2 * mall + i
                add([(y, 1.0), (e, -1.0)], -np.inf, 0)                                   # y <= z
                add([(y, 1.0), (o + 2 * e, -1.0), (o + 2 * e + 1, -1.0)], -np.inf, 0)    # y <= f
            ent = [(m, 1.0)]
            for e in range(mall):
                for a in (2 * e, 2 * e + 1):
                    ent.append((o + a, -float(net.cost[e])))
            for i, e in enumerate(X):
                y = o + 2 * mall + i
                ent += [(o + 2 * e, -float(delay[e])), (o + 2 * e + 1, -float(delay[e])), (y, float(delay[e]))]
            add(ent, 0, np.inf)                                                          # theta >= Weglänge unter X
        else:
            for e in X:
                add([(o + 2 * e, 1.0), (o + 2 * e + 1, 1.0), (e, -1.0)], -np.inf, 0)    # f_e <= z_e
            ent = [(m, 1.0)]
            for e in range(mall):
                for a in (2 * e, 2 * e + 1):
                    ent.append((o + a, -float(net.cost[e])))
            add(ent, 0, np.inf)
    A = coo_matrix((vals, (rows, cols)), shape=(r, nv)).tocsr()
    c = np.zeros(nv)
    c[m] = 1.0
    integrality = np.zeros(nv)
    integrality[:m] = 1
    ub = np.full(nv, np.inf)
    ub[:m] = 1
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=integrality, bounds=Bounds(np.zeros(nv), ub),
               options={"mip_rel_gap": 0, "time_limit": time_limit})
    if res.status == 2:
        return None, float("inf")      # für jede Härtung trennt einer der erzeugten Angriffe: das Optimum ist unendlich
    if res.status != 0 or res.x is None:
        raise RowGenError(f"Master nicht bewiesen optimal: Status {res.status}, {res.message}")
    H = tuple(e for e in range(m) if res.x[e] > 0.5)
    return H, float(res.x[m])


def row_generation(ctx, h, time_limit=60.0, max_rounds=C.ROWGEN_MAX_ROUNDS):
    """Optimum der Härtung mit höchstens h Kanten (immer h Kanten genügen: Härten schadet bei hc = 0 nie). `ctx` ist ein `hga_harden.Ctx` mit hc = 0."""
    assert ctx.hc == 0, "Zeilenerzeugung ist für kostenloses Härten formuliert"
    net = ctx.net
    cuts = [()]
    res = RowGenResult(value=float("nan"), H=(), masters=0)
    while True:
        H, theta = _solve_master(net, h, ctx.mode, ctx.delay, cuts, time_limit)
        res.masters += 1
        if H is None:      # Master unzulässig: jede Härtung wird von einem erzeugten Angriff getrennt (Entfernung, k = λ)
            res.value, res.H, res.cuts = float("inf"), (), list(cuts)
            res.rounds.append((theta, float("inf"), ()))
            return res
        L, X, _ = ctx.lstar(H)
        res.rounds.append((theta, L, H))
        if L <= theta + 1e-6:
            res.value, res.H, res.cuts = L, H, list(cuts)
            return res
        if tuple(X) in cuts:
            raise RowGenError("derselbe Angriff wurde schon erzeugt, ohne dass theta steigt")
        cuts.append(tuple(X))
        if res.masters >= max_rounds:
            raise RowGenError(f"mehr als {max_rounds} Master-Aufrufe")


def optimum_with_check(ctx, h):
    """Zeilenerzeugung mit Rückfall: Scheitert sie (Status, Zeit), wird, wenn die Aufzählung klein genug ist, aufgezählt; sonst Fehler."""
    from math import comb

    from hga_harden import enum_optimum

    try:
        rg = row_generation(ctx, h)
        return rg.value, "Zeilenerzeugung", rg
    except RowGenError:
        if comb(ctx.net.m, h) <= C.ENUM_LIVE_LIMIT * 4:
            return enum_optimum(ctx, h)[0], "Aufzählung (Rückfall)", None
        raise



"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Netze: Gitter als Raster, Hub-Netz mit Position, gehärtete Kanten grün und dick, angegriffene Kanten rot gestrichelt, der kürzeste Weg nach dem Angriff orange."""

import plotly.graph_objects as go

import hga_attack as T
import hga_constants as C

INF = float("inf")


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def path_after(net, mode, delay, X, cost=None):
    """Kürzester Weg (Kantenliste) und seine Länge, nachdem die Menge X angegriffen wurde (ohne Härtung der Kanten in X: der Aufrufer übergibt nur Angriffe auf nicht gehärtete Kanten)."""
    extra = [0] * net.mall
    removed = bytearray(net.mall)
    for e in X:
        if mode == "verz":
            extra[e] = delay[e]
        else:
            removed[e] = 1
    L, P = T.shortest_path(net, net.cost if cost is None else cost, extra, removed)
    return L, P


def _line(x0, y0, x1, y1):
    return [x0, x1, None], [y0, y1, None]


def build_network(net, delay, mode, hardened=(), attacked=(), path=(), title=""):
    """Netz mit gehärteten Kanten (grün), angegriffenen Kanten (rot gestrichelt) und dem kürzesten Weg nach dem Angriff (orange)."""
    pos = net.pos
    fig = go.Figure()
    hardened, attacked, path = set(hardened), set(attacked), set(path)

    def trace(edges, color, width, dash, name, show):
        xs, ys = [], []
        for e in edges:
            u, v = net.edges[e]
            a, b = _line(pos[u][0], pos[u][1], pos[v][0], pos[v][1])
            xs += a
            ys += b
        if edges or show:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=width, dash=dash), name=name, hoverinfo="skip", showlegend=show))

    plain = [e for e in range(net.m) if e not in hardened and e not in attacked]
    trace(plain, C.COLOR_EDGE, 1.5, "solid", "Straße", False)
    trace(sorted(path), C.COLOR_PATH, 7, "solid", "kürzester Weg nach dem Angriff", True)
    trace(sorted(hardened), C.COLOR_HARD, 5, "solid", "gehärtet", True)
    trace(sorted(attacked), C.COLOR_ATTACK, 3, "dash", "angegriffen (Verzögerung)" if mode == "verz" else "angegriffen (entfernt)", True)
    terminals = [e for e in range(net.m, net.mall)]
    if terminals:
        trace(terminals, "rgba(120,120,120,0.35)", 1, "dot", "Terminal-Kante (Länge 0, unsperrbar)", False)
    # Kantenbeschriftung (Kosten, bei Verzögerung die Verzögerung) und Hover an der Kantenmitte
    mx, my, hov = [], [], []
    for e in range(net.m):
        u, v = net.edges[e]
        mx.append((pos[u][0] + pos[v][0]) / 2)
        my.append((pos[u][1] + pos[v][1]) / 2)
        hov.append(f"Kante {e}: Kosten {net.cost[e]}" + (f", Verzögerung {delay[e]}" if mode == "verz" else ", Entfernung möglich") + (", gehärtet" if e in hardened else ""))
    fig.add_trace(go.Scatter(x=mx, y=my, mode="markers", marker=dict(size=9, color="rgba(0,0,0,0)"), hovertext=hov, hoverinfo="text", showlegend=False))
    if net.m <= 25:
        for e in range(net.m):
            fig.add_annotation(x=mx[e], y=my[e], text=str(net.cost[e]), showarrow=False, font=dict(size=10), bgcolor="rgba(255,255,255,0.88)", bordercolor="rgba(0,0,0,0)")
    nx_, ny_, txt, col = [], [], [], []
    for v in range(net.n):
        nx_.append(pos[v][0])
        ny_.append(pos[v][1])
        txt.append("s" if v == net.s else ("t" if v == net.t else ""))
        col.append("#1f77b4" if v == net.s else ("#d62728" if v == net.t else C.COLOR_NODE))
    fig.add_trace(go.Scatter(x=nx_, y=ny_, mode="markers+text", marker=dict(size=[16 if t else 8 for t in txt], color=col), text=txt, textposition="top center",
                             textfont=dict(size=13), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(title=dict(text=title, font=dict(size=14)))
    return _base(fig, 340)


def build_budget_curve(vals, p, L0, key="budget"):
    """L*(h) über dem Budget h, mit L0 (kein Schaden) und der Marke p (Zahl der Straßen des kürzesten Weges)."""
    xs = list(range(len(vals)))
    ys = [None if v == INF else v for v in vals]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=C.COLOR_LINE, width=3), name="L*(h), beste Härtung",
                             hovertemplate="h = %{x}: L* = %{y}<extra></extra>"))
    fig.add_hline(y=L0, line=dict(color=C.COLOR_HARD, dash="dot"), annotation_text="L0 (kein Schaden)", annotation_position="bottom right")
    if p <= xs[-1]:
        fig.add_vline(x=p, line=dict(color=C.COLOR_PATH, dash="dash"), annotation_text=f"p = {p}", annotation_position="top")
    unendlich = [x for x, v in zip(xs, vals) if v == INF]
    if unendlich:
        top = max([v for v in vals if v != INF] + [L0]) * 1.1 + 1
        fig.add_trace(go.Scatter(x=unendlich, y=[top] * len(unendlich), mode="markers+text", text=["∞"] * len(unendlich), textposition="top center", marker=dict(size=10, color=C.COLOR_ATTACK),
                                 name="L* = ∞ (getrennt)", hoverinfo="skip"))
    fig.update_xaxes(title_text="Härtungsbudget h", dtick=1)
    fig.update_yaxes(title_text="L* (Weglänge nach dem besten Angriff)")
    return _base(fig)


def build_strip(values_by_rule, title=""):
    """Anteil je Regel über die Zellen (jeder Punkt eine Zelle: (k, h, Instanzsatz)); Punkte mit gleichem Wert werden leicht versetzt."""
    fig = go.Figure()
    names = {"B": "B Betweenness", "S": "S Einzelschaden", "A": "A bester Angriff", "G": "G gierig"}
    colors = {"B": "#9467bd", "S": "#2ca02c", "A": "#ff7f0e", "G": "#1f77b4"}
    for i, nm in enumerate("BSAG"):
        ys = [y for y in values_by_rule.get(nm, []) if y is not None]
        xs = [i + 0.22 * ((j % 7) - 3) / 3 for j in range(len(ys))]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=7, color=colors[nm], opacity=0.7), name=names[nm],
                                 hovertemplate="Anteil %{y:.2f}<extra></extra>"))
    fig.update_xaxes(tickmode="array", tickvals=[0, 1, 2, 3], ticktext=[names[n] for n in "BSAG"], range=[-0.6, 3.6])
    fig.update_yaxes(title_text="Anteil am Gewinn der besten Härtung", range=[-0.05, 1.08])
    fig.update_layout(title=dict(text=title, font=dict(size=14)))
    return _base(fig)


def build_budget_distribution(stats_by_mode):
    """Median des verbleibenden Schadens je Budget h aus dem eingefrorenen Raster, eine Linie je Angriffsart."""
    fig = go.Figure()
    for mode, color in (("verz", C.COLOR_LINE), ("entf", C.COLOR_ATTACK)):
        st = stats_by_mode.get(mode)
        if not st:
            continue
        fig.add_trace(go.Scatter(x=[r["h"] for r in st], y=[r["verbleibend_median"] for r in st], mode="lines+markers", line=dict(color=color, width=3),
                                 name="Verzögerung" if mode == "verz" else "Entfernung", hovertemplate="h = %{x}: Median %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Härtungsbudget h", dtick=1)
    fig.update_yaxes(title_text="verbleibender Schaden (Median)", range=[-0.05, 1.08])
    return _base(fig, 320)


def build_hc(stats):
    """Anteil der Instanzen, in denen die Regel schlechter ist als nichts zu härten, über den Härtungskosten HC (eingefroren)."""
    fig = go.Figure()
    hcs = list(stats)
    names = {"B": "B Betweenness", "S": "S Einzelschaden", "A": "A bester Angriff", "G": "G gierig", "opt": "Optimum"}
    colors = {"B": "#9467bd", "S": "#2ca02c", "A": "#ff7f0e", "G": "#1f77b4", "opt": "#555555"}
    for nm in ("B", "S", "A", "G", "opt"):
        fig.add_trace(go.Scatter(x=hcs, y=[stats[h][nm] for h in hcs], mode="lines+markers", name=names[nm], line=dict(color=colors[nm], width=2.5, dash="dot" if nm == "opt" else "solid"),
                                 hovertemplate="HC = %{x}: %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Härtungskosten HC (Mehrkosten je gehärteter Kante im Normalbetrieb)", dtick=1)
    fig.update_yaxes(title_text="Anteil Instanzen schlechter als nichts härten", range=[-0.02, 1.0])
    return _base(fig, 320)


def build_rounds(rounds):
    """Zeilenerzeugung: je Runde die untere Schranke theta und L*(H) der Härtung des Masters."""
    xs = list(range(1, len(rounds) + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r[0] for r in rounds], mode="lines+markers", name="theta (untere Schranke)", line=dict(color=C.COLOR_HARD, width=3)))
    fig.add_trace(go.Scatter(x=xs, y=[None if r[1] == INF else r[1] for r in rounds], mode="lines+markers", name="L*(H) der Master-Härtung", line=dict(color=C.COLOR_ATTACK, width=3, dash="dash")))
    fig.update_xaxes(title_text="Runde (Master-Aufruf)", dtick=1)
    fig.update_yaxes(title_text="Weglänge")
    return _base(fig, 300)

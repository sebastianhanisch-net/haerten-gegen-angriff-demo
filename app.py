"""Härten gegen den besten Angriff - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Verteidiger härtet h Straßen eines Netzes (unangreifbar), danach greift eine Störung im Worst Case k nicht gehärtete Straßen an (verzögern oder entfernen),
und der Verkehr fährt den kürzesten Weg: min-max-min. Verglichen werden Härtungsregeln mit dem Optimum (Aufzählung und Zeilenerzeugung); alle Daten sind erfunden.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import hga_constants as C
import hga_evaluation as ev
import hga_measure as M
import hga_verdicts as V
import hga_visualization as Vz
from hga_layout import dunkles_design, kopf_css
from hga_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Härten gegen den besten Angriff – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _budget(settings):
    return ev.budget_curve(settings)


@st.cache_data(show_spinner=False)
def _modes(settings):
    return ev.mode_comparison(settings)


@st.cache_data(show_spinner=False)
def _rowgen(settings):
    return ev.rowgen_live(settings)


@st.cache_data(show_spinner=False)
def _tables():
    return M.load_tables()


def _kanten_text(net, edges):
    """Kantennummern der Menge (Hover im Netz zeigt Kosten); leere Menge als Strich."""
    return ", ".join(f"K{e}" for e in sorted(edges)) if edges else "–"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in hga_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🛡️ Härten gegen den besten Angriff")
st.markdown(
    """
Ein **Verteidiger** (hier: ein Verkehrsplaner) darf **h Straßen härten**: Sie bleiben auch bei einer Störung befahrbar und unverändert. Danach trifft eine **Störung im Worst Case** bis zu **k nicht gehärtete Straßen**
(Verzögerung oder Sperrung), und der Verkehr fährt den **kürzesten Weg**. Gefragt ist, **welche Straßen man härten sollte**, wenn man den Angriff nach der Härtung neu rechnet, und wie weit einfache Regeln
(Betweenness, Einzelschaden) vom besten Ergebnis entfernt sind. Alle Netze und Zahlen sind **erfunden**; die Demo ist keine Beratung für ein echtes Netz.

Weiter unten: **🔬 Experiment 1 bis 6**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/haerten-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Sie dürfen nur wenige Straßen schützen. Eine geschützte Straße kann nicht mehr gestört werden. Danach wählt die Störung unter den übrigen Straßen die schlimmsten, und der Verkehr fährt den schnellsten Weg, der bleibt. Weil die Störung nach dem Schutz neu wählt, reicht es nicht, die Stellen zu sichern, die ohne Schutz getroffen würden: Oft gibt es eine gleich schlimme Ausweichmöglichkeit. Hier können Sie einfache Faustregeln mit dem besten Schutzplan vergleichen, an erfundenen Netzen. Gehärtete Straßen gelten als völlig sicher und kostenlos.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/haerten-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das Härten gegen den besten Angriff", expanded=True):
    st.markdown(
        """
1. **Härten (Verteidiger):** Wähle h Straßen; sie sind danach unangreifbar und kosten im Normalbetrieb nichts extra (Härtungskosten HC zeigt Experiment 5).
2. **Angreifen (Störung, Worst Case):** Die Störung wählt aus den übrigen Straßen bis zu k so, dass der kürzeste Weg von s nach t möglichst lang wird. **Verzögerung** macht eine Kante um ihre
   Verzögerung länger, **Entfernung** lässt sie wegfallen. Der Angriff wird **exakt** berechnet (Verzweigung auf den Kanten eines kürzesten Weges) und **nach der Härtung neu**.
3. **Fahren (Verkehr):** Der kürzeste Weg im gestörten Netz ergibt **L\\*(H)**, die Weglänge nach dem besten Angriff. Je kleiner, desto besser die Härtung.
4. **Regeln gegen das Optimum:** **B** höchste globale Betweenness, **S** Straße mit dem größten Einzelschaden auf dem kürzesten Weg, **A** Kanten eines besten Angriffs ohne Härtung, **G** gierig mit exakter Bewertung,
   **R** zufällig. Das **Optimum** kommt aus der Aufzählung aller Härtungsmengen oder aus der **Zeilenerzeugung** (Row Generation: ein MILP über die Härtung, das Angriffe nach und nach als Zeilen aufnimmt).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Netz**")
    family = st.selectbox(
        "Netzfamilie", list(C.FAMILY_INFO), key="family_sel", format_func=lambda f: C.FAMILY_INFO[f][0],
        help="Super-Terminals: Quelle und Senke hängen über unsperrbare Kanten der Länge 0 an einer Randspalte (Gitter) bzw. an je 4 Speichen (Hub-Netz). Ecken: s und t sind Knoten des Netzes. "
        "Die Familien mit Kantenzahl und Kosten stehen unten in der Tabelle „Netzfamilien dieser Demo“.",
    )
    mode = st.radio("Angriffsart", list(C.MODES), key="mode_sel", format_func=lambda m: C.MODES[m],
                    help="Verzögerung: die Kante wird um ihre Verzögerung länger. Entfernung: die Kante fällt weg (nie mehr als λ − 1 Kanten, damit nie getrennt wird; Ausnahme: das Lehrnetz).")
    regime = st.radio("Verzögerung", list(C.REGIMES), key="regime_sel", format_func=lambda r: C.REGIMES[r], disabled=(family == "drei" or mode == "entf"),
                      help="Nur bei Verzögerung im Zufallsnetz wirksam; im Lehrnetz ist die Verzögerung fest 10 je Kante, bei Entfernung gibt es keine.")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)
    st.markdown("**Störung und Härtung**")
    k = st.slider("Störung greift k Kanten an", *bounds("k_slider"), key="k_slider", help="Bei Entfernung wird k auf λ − 1 begrenzt (λ = Zahl der Kanten eines kleinsten Schnitts).")
    h = st.slider("Verteidiger härtet h Kanten", *bounds("h_slider"), key="h_slider", help="Gehärtete Kanten sind unangreifbar; im Normalbetrieb kosten sie nichts extra.")

sync_query_params({"family_sel": family, "mode_sel": mode, "regime_sel": regime, "k_slider": int(k), "h_slider": int(h), "seed_input": int(seed)})

settings = ev.Settings(family, mode, regime, int(k), int(h), int(seed))
with st.spinner("Rechne Regeln und Optimum (Zeilenerzeugung); lokal meist unter 2 Sekunden, in der Cloud nicht gemessen …"):
    a = _analysis(settings)
tables = _tables()

# --- Experiment 1: Härten, dann Angreifen (live) --------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 1: Härten, dann Angreifen")
net = a.net
st.caption(f"{C.FAMILY_INFO[family][0]}: {net.m} Straßen, Quelle s und Senke t; erfundene Daten. λ = {a.lam} (kleinste Zahl von Kanten, deren Entfernung s und t trennt).")
if a.k_eff != settings.k:
    st.info(f"Bei Entfernung wird k auf {a.k_eff} begrenzt (λ = {a.lam}, k ≤ λ − 1): sonst könnte die Störung Quelle und Senke trennen.")
elif mode == "entf" and family == "drei" and settings.k >= a.lam:
    st.info(f"Lehrfall: k = {settings.k} ≥ λ = {a.lam}, die Störung kann Quelle und Senke trennen (L* = ∞). In den anderen Netzen gilt k ≤ λ − 1.")

m1, m2, m3, m4 = st.columns(4)
m1.metric("L0 (ohne Angriff)", ev.fmt_len(a.L0), help="Kürzester Weg ohne Störung.")
m2.metric("L* ohne Härtung", ev.fmt_len(a.Lnone), delta=(f"{a.Lnone - a.L0:+g} gegen L0" if a.Lnone != ev.INF else None), delta_color="inverse")
m3.metric("L* mit bester Härtung", ev.fmt_len(a.opt_value), delta=(f"{a.opt_value - a.Lnone:+g} gegen ohne Härtung" if a.Lnone != ev.INF and a.opt_value != ev.INF else None), delta_color="inverse")
m4.metric("p (Straßen des kürzesten Weges)", a.p, help="Ab h = p kann man den ganzen kürzesten Weg härten: dann ist der Schaden ganz weg.")

rule_names = {"opt": "Optimum", "S": "S Einzelschaden", "B": "B Betweenness", "A": "A bester Angriff", "G": "G gierig"}
shown = st.selectbox("Gehärtete Kanten im Netz zeigen", list(rule_names), format_func=lambda r: rule_names[r], key="view_rule")
H_shown = a.opt_H if shown == "opt" else a.rules[shown][0]
L_shown = a.opt_value if shown == "opt" else a.rules[shown][1]
X_after = a.attack_after[shown]
c1, c2 = st.columns(2)
with c1:
    L_before, P_before = Vz.path_after(net, mode, a.delay, a.Xnone)
    st.plotly_chart(Vz.build_network(net, a.delay, mode, (), a.Xnone, P_before, f"Ohne Härtung: bester Angriff, L* = {ev.fmt_len(a.Lnone)}"), width="stretch", key="net_before")
with c2:
    L_after, P_after = Vz.path_after(net, mode, a.delay, X_after)
    st.plotly_chart(Vz.build_network(net, a.delay, mode, H_shown, X_after, P_after, f"Gehärtet ({rule_names[shown]}): bester Angriff, L* = {ev.fmt_len(L_shown)}"), width="stretch", key="net_after")
st.caption("Grün: gehärtete Kanten (unangreifbar). Rot gestrichelt: die angegriffenen Kanten des besten Angriffs. Orange: kürzester Weg nach dem Angriff. Beschriftung: Kosten der Straße (Hover: Verzögerung).")

rows = []
for nm in ("B", "S", "A", "G"):
    H, L = a.rules[nm]
    rows.append({"Regel": rule_names[nm], "Gehärtete Kanten": _kanten_text(net, H), "L*": ev.fmt_len(L), "Gewinn": ("–" if a.Lnone == ev.INF else f"{a.Lnone - L:g}"),
                 "Anteil am Gewinn des Optimums": ev.fmt_share(ev.share_of(a, L))})
rows.append({"Regel": "R zufällig (Mittel über 10)", "Gehärtete Kanten": "zufällig", "L*": f"{a.L_random:.1f}".replace(".", ","), "Gewinn": ("–" if a.Lnone == ev.INF else f"{a.Lnone - a.L_random:.1f}".replace(".", ",")),
             "Anteil am Gewinn des Optimums": ev.fmt_share(ev.share_of(a, a.L_random))})
rows.append({"Regel": "Optimum (Zeilenerzeugung)", "Gehärtete Kanten": _kanten_text(net, a.opt_H), "L*": ev.fmt_len(a.opt_value), "Gewinn": ("–" if a.Lnone == ev.INF else f"{a.Lnone - a.opt_value:g}"),
             "Anteil am Gewinn des Optimums": ev.fmt_share(1.0 if a.Lnone != ev.INF and a.Lnone > a.opt_value else None)})
st.dataframe(rows, hide_index=True, width="stretch")
st.caption("Anteil = Gewinn der Regel ÷ Gewinn des Optimums (Gewinn = L* ohne Härtung − L* mit Härtung), eine einzige Instanz. Die Spannen über viele Instanzen zeigt Experiment 2.")
kind, text = ev.verdict_instance(a)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 2: Regeln im Vergleich (eingefroren) ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Regeln im Vergleich (eingefroren)")
st.markdown(
    "Je Zelle (Familie, Angriffsart, k, h, Instanzsatz) der **Anteil** jeder Regel am mittleren Gewinn der besten Härtung, gleiche Instanzen. Das Optimum ist die Aufzählung aller Härtungsmengen. "
    "Eingefroren aus `hga_tables.json` (Erzeuger `tools/hga_make_tables.py`), nichts auf diesen Instanzen abgestimmt."
)
fams2 = [f for f in ("grid4S", "grid5S", "hubS", "grid4E", "grid5E", "hubE")]
e2a, e2b = st.columns(2)
fam2 = e2a.selectbox("Familie", fams2, format_func=lambda f: C.FAMILY_INFO[f][0], key="e2_family")
modes2 = [md for md in ("verz", "entf") if V.has_cells(tables["regeln"], fam2, md)]
mode2 = e2b.radio("Angriffsart", modes2, format_func=lambda md: C.MODES[md], key="e2_mode", horizontal=True)
view = V.regeln_view(tables["regeln"], fam2, mode2)
st.plotly_chart(Vz.build_strip(view["points"], f"{C.FAMILY_INFO[fam2][0]}, {C.MODES[mode2].split(' (')[0]}: je ein Punkt pro Zelle (k, h, Instanzsatz)"), width="stretch", key="e2_chart")
st.dataframe(view["table"], hide_index=True, width="stretch")
kind, text = V.verdict_regeln_view(view)
getattr(st, kind)(text)
kind, text = V.verdict_regeln_gesamt(tables["regeln"])
getattr(st, kind)(text)
st.markdown("**Terminalwahl als Regler** (Gitter 4×4, Verzögerung, gleiche Zellen):")
st.dataframe(V.terminal_table(tables["regeln"]), hide_index=True, width="stretch")
kind, text = V.verdict_terminals(tables["regeln"])
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 3: Das Budget -----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Das Budget – Plateau und Schwelle")
st.caption("Live für die Instanz der Seitenleiste (Optimum je h mit der Zeilenerzeugung, lokal meist unter 2 Sekunden); darunter die eingefrorene Verteilung.")
with st.spinner("Rechne das Optimum für h = 1 bis 4 (Zeilenerzeugung, lokal meist unter 2 Sekunden, in der Cloud nicht gemessen) …"):
    vals, p3, L03, k3 = _budget(settings)
st.plotly_chart(Vz.build_budget_curve(vals, p3, L03), width="stretch", key="e3_curve")
kind, text = ev.verdict_budget(vals, p3, L03)
getattr(st, kind)(text)
st.markdown("**Verteilung über viele Instanzen** (eingefroren): Median des verbleibenden Schadens (L*(h) − L0) ÷ (L*(leer) − L0), Gitter mit Super-Terminals, k = 2.")
b_stats = {fam_: {md: M.budget_stats(tables["budget"], fam_, md, 2) for md in ("verz", "entf")} for fam_ in ("grid4S", "grid5S")}
fam3 = st.radio("Familie", ["grid4S", "grid5S"], format_func=lambda f: C.FAMILY_INFO[f][0], key="e3_family", horizontal=True)
st.plotly_chart(Vz.build_budget_distribution(b_stats[fam3]), width="stretch", key="e3_dist")
st.dataframe(V.budget_table(b_stats[fam3]), hide_index=True, width="stretch")
kind, text = V.verdict_budget_frozen(tables["budget"])
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 4: Entfernen statt Verzögern --------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Entfernen statt Verzögern")
st.caption("Dieselbe Instanz mit beiden Angriffsarten (k, h und Zufalls-Seed der Seitenleiste). Bei Entfernung gilt k ≤ λ − 1, außer im Lehrnetz.")
cmp = _modes(settings)
e4a, e4b = st.columns(2)
for col, md in ((e4a, "verz"), (e4b, "entf")):
    ax = cmp[md]
    col.metric(f"{C.MODES[md].split(' (')[0]}: L* ohne Härtung → Optimum", f"{ev.fmt_len(ax.Lnone)} → {ev.fmt_len(ax.opt_value)}", help=f"k = {ax.k_eff}, h = {settings.h}")
kind, text = ev.verdict_modes(cmp)
getattr(st, kind)(text)
st.markdown("**Über viele Instanzen** (eingefroren, gleiche Netze und Verzögerungen, k = 2, h = 2): mittlerer Gewinn des Optimums.")
st.dataframe(V.modes_table(tables["regeln"]), hide_index=True, width="stretch")
kind, text = V.verdict_modes_frozen(tables["regeln"])
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 5: Falle „Härten schadet“ ------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Die Falle „Härten schadet (Braess)?“")
st.markdown(
    "Kostet eine gehärtete Kante im Normalbetrieb mehr (Härtungskosten **HC**), kann eine Härtung den Verkehr verschlechtern. Das ist **kein Braess-Effekt**: Die Mehrkosten sind real, "
    "die Störung verliert nur Möglichkeiten. Live: das Lehrnetz mit drei Wegen (k = 2, Verzögerung 10). Eingefroren: Gitter 4×4, Verzögerung, k = 2, h = 1, 60 Instanzen."
)
hc_live = st.select_slider("Härtungskosten HC (Lehrnetz, live)", options=list(C.HC_OPTIONS), value=3, key="e5_hc")
r5 = ev.hc_lehrnetz(int(hc_live))
kind, text = ev.verdict_hc_lehrnetz(r5)
getattr(st, kind)(text)
hc_st = M.hc_stats(tables["hc"])
st.plotly_chart(Vz.build_hc(hc_st), width="stretch", key="e5_chart")
st.dataframe(V.hc_table(hc_st), hide_index=True, width="stretch")
kind, text = V.verdict_hc_frozen(hc_st)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 6: Zeilenerzeugung statt Aufzählung --------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Zeilenerzeugung statt Aufzählung")
st.caption("Live für die Instanz der Seitenleiste (h mindestens 1): Das Master-MILP wählt eine Härtung, der exakte Angriff liefert eine neue Zeile, bis L*(H) = θ.")
with st.spinner("Zeilenerzeugung, und bei kleinem C(m, h) zusätzlich die Aufzählung (Dauer in der Cloud nicht gemessen) …"):
    r6 = _rowgen(settings)
st.plotly_chart(Vz.build_rounds(r6["rg"].rounds), width="stretch", key="e6_rounds")
kind, text = ev.verdict_rowgen(r6)
getattr(st, kind)(text)
rg_stats = M.rowgen_stats(tables["rowgen"])
st.markdown("**Über viele Instanzen** (eingefroren): Zeilenerzeugung gegen Aufzählung, je 12 Instanzen je Zelle.")
st.dataframe(V.rowgen_table(rg_stats), hide_index=True, width="stretch")
kind, text = V.verdict_rowgen_frozen(rg_stats)
getattr(st, kind)(text)

st.markdown("---")

# --- Netzfamilien und Grenzen -------------------------------------------------------------------------------------------------------------------

st.subheader("🗺️ Netzfamilien dieser Demo")
st.dataframe(
    [{"Familie": lab, "Sperrbare Kanten": m_, "Kosten": txt} for key_, (lab, m_, txt) in C.FAMILY_INFO.items()], hide_index=True, width="stretch",
)
st.caption("Zahlen aus verschiedenen Netzfamilien sind nicht vergleichbar, auch wenn sie denselben Namen tragen: Das Hub-Netz dieser Demo hat 46 Kanten, andere Demos der Linie haben eigene Hub-Netze.")

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(V.GRENZEN_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/haerten-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** *Gegeben:* ein Straßennetz mit Quelle $s$, Senke $t$ und Längen $c_e$, die Budgets $h$ (Härtung) und $k$ (Störung). *Gesucht:* die Härtung $H$, nach der der kürzeste Weg auch beim schlimmsten Angriff möglichst kurz bleibt.

| Symbol | Bedeutung |
|---|---|
| $E_R$, $e$ | Straßen, die gestört und gehärtet werden können; eine Straße |
| $c_e$, $d_e$ | Länge der Straße $e$ und ihre Verzögerung bei Störung |
| $H$, $h$ | Härtung des Verteidigers und ihr Budget ($\lvert H \rvert \le h$) |
| $X$, $k$ | Angriff der Störung auf nicht gehärtete Straßen und sein Budget ($\lvert X \rvert \le k$) |
| $P$, $\ell_X(P)$ | Weg von $s$ nach $t$ und seine Länge unter dem Angriff $X$ |
| $L^*(H)$, $L^*(\emptyset)$ | Länge nach dem besten Angriff, mit Härtung $H$ und ohne Härtung |
| $z_e$, $\theta$, $f^X_e$, $y^X_e$ | Master der Zeilenerzeugung: Härtung ja/nein, Schranke, Fluss und Hilfsgröße je Angriff $X$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/haerten-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(V.MATH_INTRO)
    st.markdown("**Zielgröße.** Der Verteidiger wählt eine Härtung, die Störung einen Angriff, der Verkehr einen Weg (min-max-min):")
    st.latex(r"\min_{H \subseteq E_R,\ |H| \le h}\ \ L^*(H), \qquad L^*(H) = \max_{X \subseteq E_R \setminus H,\ |X| \le k}\ \ \min_{P \in \mathcal{P}_{st}}\ \ \ell_X(P)")
    st.markdown("**Weglänge unter Angriff X.** Bei Verzögerung wird die Kante um $d_e$ länger, bei Entfernung steht der Weg nicht mehr zur Wahl:")
    st.latex(r"\ell_X(P) = \sum_{e \in P} \bigl(c_e + d_e\,[e \in X]\bigr) \quad \text{(Verzögerung)}, \qquad \ell_X(P) = \sum_{e \in P} c_e \ \text{ für } P \cap X = \emptyset,\ \ \infty \text{ sonst} \quad \text{(Entfernung)}")
    st.markdown("**Gewinn und Anteil.** Mit $L^*(\\emptyset)$ dem Wert ohne Härtung:")
    st.latex(r"\text{Gewinn}(H) = L^*(\emptyset) - L^*(H), \qquad \text{Anteil}(\text{Regel}) = \frac{\overline{\text{Gewinn}}(H_{\text{Regel}})}{\overline{\text{Gewinn}}(H_{\text{opt}})}")
    st.markdown("**Betweenness (Regel B).** Mit $\\sigma_{uv}$ der Zahl kürzester $u$-$v$-Wege und $\\sigma_{uv}(e)$ der Zahl derer durch $e$, über alle Knotenpaare, jedes Paar einmal:")
    st.latex(r"b(e) = \sum_{\{u,v\}} \frac{\sigma_{uv}(e)}{\sigma_{uv}}")
    st.markdown("**Zeilenerzeugung (Master).** Variablen: Härtung $z_e \\in \\{0,1\\}$, je erzeugtem Angriff $X$ ein Fluss $f^X \\ge 0$ von $s$ nach $t$ und (bei Verzögerung) Hilfsvariablen $y^X_e$:")
    st.latex(r"\min\ \theta \quad \text{u.\,d.\,N.}\quad \sum_{e \in E_R} z_e \le h")
    st.latex(r"\theta \ \ge\ \sum_{e} c_e f^X_e + \sum_{e \in X} d_e \bigl(f^X_e - y^X_e\bigr), \qquad y^X_e \le z_e,\quad y^X_e \le f^X_e \qquad \text{(Verzögerung, je Angriff } X\text{)}")
    st.latex(r"\theta \ \ge\ \sum_{e} c_e f^X_e, \qquad f^X_e \le z_e \ \ (e \in X) \qquad \text{(Entfernung, je Angriff } X\text{)}")
    st.markdown(
        "Zusätzlich gilt für jedes $X$ die Flusserhaltung ($+1$ in $s$, $-1$ in $t$, $0$ sonst). Für binäres $z$ ist der Weg ein Min-Cost-Flow, also ganzzahlig. "
        "**Trennung:** der exakte Angriff gegen die Härtung des Masters; ist $L^*(H) = \\theta$, ist $H$ optimal, sonst kommt der gefundene Angriff als neue Zeile hinzu."
    )
    st.markdown(V.MATH_LITERATUR)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)

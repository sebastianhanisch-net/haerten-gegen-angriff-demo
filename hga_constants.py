"""Konstanten: Regler-Grenzen, feste Annahmen, Netzfamilien, Farben und Presets."""

COST_MAX = 10                       # Straßenkosten der Gitter: ganze Zahlen 1..10
DELAY_MILD = (1, 10)                # Verzögerung "mild": ganze Zahlen 1..10
DELAY_STRONG = (10, 40)             # Verzögerung "stark": ganze Zahlen 10..40
LAB_DELAY = 10                      # Lehrnetz "Drei Wege": Verzögerung 10 je Kante

K_MIN, K_MAX, DEFAULT_K = 1, 3, 2
H_MIN, H_MAX, DEFAULT_H = 0, 4, 2
SEED_MAX, DEFAULT_SEED = 999999, 35
DEFAULT_FAMILY, DEFAULT_MODE, DEFAULT_REGIME = "grid4S", "verz", "mild"

# Netzfamilien dieser Demo: Schlüssel -> (Name, sperrbare Kanten, Kostenspannweite). Die Zahlen prüft tests/test_graph.py an den Generatoren.
FAMILY_INFO = {
    "grid4S": ("Gitter 4×4, Super-Terminals", 24, "Straßen 1 bis 10, Terminal-Kanten 0"),
    "grid4E": ("Gitter 4×4, Ecken", 24, "Straßen 1 bis 10"),
    "grid5S": ("Gitter 5×5, Super-Terminals", 40, "Straßen 1 bis 10, Terminal-Kanten 0"),
    "grid5E": ("Gitter 5×5, Ecken", 40, "Straßen 1 bis 10"),
    "hubS": ("Hub-Netz, Super-Terminals", 46, "Hub-Hub 1 bis 3, Speiche-Hub 3 bis 10, Speiche-Speiche 2 bis 10, Terminal-Kanten 0"),
    "hubE": ("Hub-Netz, Ecken", 46, "Hub-Hub 1 bis 3, Speiche-Hub 3 bis 10, Speiche-Speiche 2 bis 10"),
    "drei": ("Drei Wege (Lehrbeispiel)", 6, "Kosten 2 und 3"),
}
MODES = {"verz": "Verzögerung (Kante wird länger)", "entf": "Entfernung (Kante fällt weg)"}
REGIMES = {"mild": "mild (Verzögerung 1 bis 10)", "stark": "stark (Verzögerung 10 bis 40)"}
RULES = {
    "B": "B Betweenness",
    "S": "S Einzelschaden",
    "A": "A bester Angriff",
    "G": "G gierig, exakt bewertet",
    "R": "R zufällig",
    "opt": "Optimum",
}

HC_OPTIONS = (0, 1, 2, 3, 5, 8)     # Härtungskosten HC (Mehrkosten einer gehärteten Kante im Normalbetrieb) der Falle in Experiment 5
ENUM_LIVE_LIMIT = 2500             # so viele Härtungsmengen darf die Aufzählung live höchstens prüfen (Belegzeile in Experiment 6)
ROWGEN_MAX_ROUNDS = 200             # Sicherung der Zeilenerzeugung
RANDOM_REPEATS = 10                 # Regel R: Mittel über so viele zufällige Härtungen

# Messraster der eingefrorenen Tabellen (Erzeuger: tools/hga_make_tables.py), Zufalls-Seeds siehe hga_measure.py. Nichts davon ist abgestimmt:
# kein Regler, keine Regel und kein Schwellenwert wurde auf diesen Instanzen gewählt.
SEED_BASE = 25_000_000

COLOR_HARD = "#2F6B65"              # gehärtete Kanten
COLOR_ATTACK = "#c0392b"            # angegriffene Kanten
COLOR_PATH = "#e08a00"              # kürzester Weg
COLOR_EDGE = "rgba(150,150,150,0.75)"
COLOR_LINE = "#4c78a8"
COLOR_NODE = "#555555"

PRESETS = {
    "Standardfall: Gitter 4×4, k = 2, h = 2": {"family": "grid4S", "mode": "verz", "regime": "mild", "k": 2, "h": 2, "seed": DEFAULT_SEED},
    "Drei Wege: eine Härtung ändert nichts (k = 2, h = 1)": {"family": "drei", "mode": "verz", "regime": "mild", "k": 2, "h": 1, "seed": DEFAULT_SEED},
    "Drei Wege: ein ganzer Weg gehärtet (k = 2, h = 2)": {"family": "drei", "mode": "verz", "regime": "mild", "k": 2, "h": 2, "seed": DEFAULT_SEED},
    "Drei Wege: Entfernen trennt (k = 3, h = 2)": {"family": "drei", "mode": "entf", "regime": "mild", "k": 3, "h": 2, "seed": DEFAULT_SEED},
    "Ohne Härtung (h = 0)": {"family": "grid4S", "mode": "verz", "regime": "mild", "k": 2, "h": 0, "seed": DEFAULT_SEED},
    "Gitter 4×4, Entfernen statt Verzögern": {"family": "grid4S", "mode": "entf", "regime": "mild", "k": 2, "h": 2, "seed": DEFAULT_SEED},
    "Gitter 4×4 mit Terminals in den Ecken": {"family": "grid4E", "mode": "verz", "regime": "mild", "k": 2, "h": 2, "seed": DEFAULT_SEED},
    "Gitter 5×5, h = 3 liegt unter der Zahl der Wegkanten": {"family": "grid5S", "mode": "verz", "regime": "mild", "k": 2, "h": 3, "seed": DEFAULT_SEED},
    "Hub-Netz (46 Kanten), k = 2, h = 2": {"family": "hubS", "mode": "verz", "regime": "mild", "k": 2, "h": 2, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Standardfall: Gitter 4×4, k = 2, h = 2": "Gitter 4×4 mit Super-Quelle und -Senke (24 Straßen), Verzögerung mild, Störung greift 2 Kanten an, Verteidiger härtet 2.",
    "Drei Wege: eine Härtung ändert nichts (k = 2, h = 1)": "Lehrnetz mit drei getrennten Wegen: Mit k = 2 trifft die Störung zwei Wege. Eine einzelne gehärtete Kante lässt den Schaden unverändert (Plateau).",
    "Drei Wege: ein ganzer Weg gehärtet (k = 2, h = 2)": "Lehrnetz: Wird ein ganzer Weg (beide Kanten) gehärtet, ist der Schaden ganz weg. Die Zahl der Wegkanten p = 2 ist die Schwelle.",
    "Drei Wege: Entfernen trennt (k = 3, h = 2)": "Lehrfall, bewusst gegen die Regel k ≤ λ − 1: Mit k = 3 = λ trennt die Störung ohne Härtung Quelle und Senke (L* unendlich). Mit h = 2 ist es nur bei ganz gehärtetem Weg endlich.",
    "Ohne Härtung (h = 0)": "Kein Härten: Gewinn null, alle Regeln und das Optimum stimmen überein.",
    "Gitter 4×4, Entfernen statt Verzögern": "Gleiches Netz wie der Standardfall, aber die Störung entfernt Kanten statt sie zu verzögern (k ≤ λ − 1, damit sie nie trennt).",
    "Gitter 4×4 mit Terminals in den Ecken": "Quelle oben links, Senke unten rechts statt Super-Terminals. Die Terminalwahl verändert, wie gut die Betweenness-Regel härtet.",
    "Gitter 5×5, h = 3 liegt unter der Zahl der Wegkanten": "Gitter 5×5 mit Super-Terminals (40 Straßen): Der kürzeste Weg hat mindestens 4 Straßen, drei gehärtete Kanten reichen nicht, ihn ganz zu härten (dann wäre der Schaden weg).",
    "Hub-Netz (46 Kanten), k = 2, h = 2": "Hub-Netz mit 4 Hubs und 16 Speichen, Super-Terminals. Die Tabelle in Experiment 2 zeigt, wie die Regeln auf diesem Netz abschneiden.",
}

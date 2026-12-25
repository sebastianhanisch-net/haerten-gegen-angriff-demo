# Härten gegen den besten Angriff – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-haerten-gegen-angriff-demo.streamlit.app/)**

Fünftes Stück der Linie **Bilevel und Interdiktion** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Repository: `github.com/sebastianhanisch-net/haerten-gegen-angriff-demo`. Die anderen Stücke stehen auf der [Übersichtsseite der Linie](https://sebastianhanisch.net/konzepte-bilevel-interdiktion.html). Vehikel: ein **erfundenes Straßennetz** (Gitter 4×4 und 5×5, ein Hub-Netz mit 46 Kanten, ein Lehrnetz mit drei Wegen). Die Demo stellt eine Dreistufen-Frage in ihrer kleinsten Form: Ein Verteidiger **härtet h Straßen** (sie sind danach unangreifbar), eine **Störung im Worst Case** verzögert oder sperrt danach bis zu k der übrigen Straßen, und der Verkehr fährt den kürzesten Weg (min-max-min). Gemessen wird, wie weit einfache Härtungsregeln vom besten Ergebnis entfernt sind. Alle Daten sind erfunden; die Demo ist ein Anwendungsbeispiel und keine Beratung für ein echtes Netz.

## Warum dieses Problem

Wer ein Netz gegen Ausfälle schützen will, hat selten das Budget für alles. „Härte die meistbefahrenen Straßen“ ist die naheliegende Regel; ob sie hilft, hängt davon ab, was die Störung danach tut. Die Demo rechnet den **besten Angriff nach der Härtung neu** (auf einem exakten Verfahren) und fragt: Welche Härtungsmengen sind optimal, wie viel des möglichen Gewinns holen einfache Regeln, und wo ist die Frage anders als sie aussieht (Plateau, Schwelle, Terminalwahl, Härtungskosten)?

## Modell

Gegeben ein ungerichtetes Netz mit Quelle s und Senke t, Straßen mit ganzzahligen Kosten, bei Verzögerung dazu je Straße eine Verzögerung. Der Verteidiger wählt höchstens h Straßen (Härtung H), die Störung höchstens k Straßen außerhalb von H (Angriff X), der Verkehr den kürzesten Weg:

L\*(H) = max über X der Länge des kürzesten Weges nach dem Angriff X (Verzögerung: die Straßen in X werden länger; Entfernung: sie fallen weg). Gesucht: min über H von L\*(H). **Gewinn** von H = L\*(ohne Härtung) − L\*(H). **Anteil** einer Regel = mittlerer Gewinn der Regel ÷ mittlerer Gewinn des Optimums (gleiche Instanzen einer Zelle). Die vollständige Formulierung samt Master-Problem der Zeilenerzeugung steht im 📐-Expander der App.

### Netzfamilien dieser Demo (Kantenzahl und Kostenspannen)

| Familie | Sperrbare Straßen | Kosten | Quelle und Senke | λ (gemessen) | Straßen p des kürzesten Weges |
|---|---|---|---|---|---|
| Gitter 4×4, Super-Terminals | 24 | 1 bis 10 | je eine Kante der Länge 0 an der linken und rechten Randspalte | 4 | 3 bis 5 |
| Gitter 4×4, Ecken | 24 | 1 bis 10 | oben links, unten rechts | 2 | 6 |
| Gitter 5×5, Super-Terminals | 40 | 1 bis 10 | wie oben | 5 | 4 bis 5 |
| Gitter 5×5, Ecken | 40 | 1 bis 10 | wie oben | 2 | 8 bis 10 |
| Hub-Netz, Super-Terminals | 46 (4 Hubs, 16 Speichen, 8 Zusatzkanten) | Hub-Hub 1 bis 3, Speiche-Hub 3 bis 10, Speiche-Speiche 2 bis 10 | je 4 Speichen | 8 bis 12 | 1 bis 3 |
| Hub-Netz, Ecken | 46 | wie oben | zwei Speichen ohne gemeinsamen Hub | 2 bis 4 | 1 bis 4 |
| Drei Wege (Lehrnetz) | 6 | 2 und 3 | s und t | 3 | 2 |

λ = kleinste Zahl von Straßen, deren Entfernung s und t trennt. Zahlen anderer Demos der Linie (auch ein „Hub-Netz“ gleichen Namens) gelten für deren eigene Netze und sind mit diesen nicht vergleichbar. Die Familien-Zahlen prüfen `tests/test_graph.py` (Kantenzahl, Kostenspannen) und `tests/test_claims.py` (λ, p).

**Angriffsarten.** *Verzögerung:* die angegriffene Straße wird um ihre Verzögerung länger (Regime „mild“ 1 bis 10, „stark“ 10 bis 40, abwechselnd nach Instanznummer). *Entfernung:* die Straße fällt weg; damit die Störung Quelle und Senke nie trennt, gilt k ≤ λ − 1. Das Lehrnetz verletzt diese Regel im Preset „Entfernen trennt“ absichtlich (λ = 3, k = 3).

## Methodik

* **Exakter Angriff:** Verzweigung auf den Straßen eines aktuellen kürzesten Weges (Dijkstra), mit Menge der gehärteten Straßen; Gegenprobe ist die Vollaufzählung aller Angriffsmengen mit Bellman-Ford (unabhängiger Rechenweg).
* **Regeln.** **B** höchste globale gewichtete Kantenbetweenness (nicht auf s-t bezogen, exakt in Brüchen), ein bewusst schwacher Vergleichsgegner. **S** die Straßen des kürzesten Weges mit dem größten Einzelschaden. **A** die Straßen eines besten Angriffs ohne Härtung. **G** gierig, jede Straße exakt bewertet. **R** zufällig (Mittel über 10 Härtungen). Gleichstände entscheidet nur der Zufalls-Seed, in der kanonischen Reihenfolge der Endpunkte (die Nummerierung der Straßen ändert nichts).
* **Optimum:** Aufzählung aller Härtungsmengen (Wahrheit) und **Zeilenerzeugung** (Row Generation): ein MILP (`scipy.optimize.milp`, HiGHS, `mip_rel_gap = 0`) wählt eine Härtung, der exakte Angriff liefert eine neue Zeile, bis L\*(H) gleich der unteren Schranke θ ist. „Status 0“ ist kein Beweis: Jeder andere Status bricht ab, und der Beweis ist L\*(H) = θ, im Test verglichen mit der Aufzählung.
* **Eingefrorene Raster** (im Arbeitsablauf wurde nichts darauf abgestimmt, kein Regler und keine Schwelle wurde auf diesen Instanzen gewählt, aus den Daten ist das nicht prüfbar; die Presets mit ihrem Zufalls-Seed sind frei gewählt): `hga_tables.json`, erzeugt von `tools/hga_make_tables.py` mit SplitMix64 ohne C-Bibliothek, alle Werte ganze Zahlen. Umfang: 3 720 Zeilen (Regeln), 140 (Budget), 360 (Härtungskosten), 264 (Zeilenerzeugung).

## Befunde (gemessen, keine Behauptungen)

Alle Voraussetzungen gelten für **erfundene Familien, k ≤ 3, h ≤ 4, Härtung unangreifbar und kostenlos**, sofern nichts anderes dasteht. „Zelle“ = (Familie, Angriffsart, k, h, Instanzsatz) mit 30 bis 60 Instanzen.

| Frage | Befund | Test (`tests/…`) |
|---|---|---|
| Wie viel holt die Regel B (Betweenness)? | Gitter 4×4 mit Super-Terminals, h ≥ 2: 0,11 bis 0,40 des Gewinns der besten Härtung (mit Ecken: 0,00 bis 0,11); Hub-Netz mit Super-Terminals bei h ≥ 2: 0,02 bis 0,03; Hub-Netz mit Ecken höchstens 0,01 | `test_claims`: `test_betweenness_im_gitter…`, `…im_hub_netz…` |
| Wie viel holt S (Einzelschaden)? | Hub-Netz mit Super-Terminals 0,95 bis 0,99 (h ≥ 2); Gitter 4×4 mit Super-Terminals 0,26 bis 0,91; bei h = 3 ist das der Schwelleneffekt (0,84 bis 0,91, siehe unten), der Zusammenhang folgt aus p im Median 3 und ist nicht gesondert gemessen | `test_einzelschaden…`, `test_einzelschaden_bei_h_gleich_p…` |
| Und die gierige Regel G? | h = 1: gleich dem Optimum (folgt aus der Definition). Gitter 4×4, h = 2: trifft das Optimum in 0,55 bis 0,77 der Instanzen einer Zelle, h = 3: in 0,08 bis 0,43; Anteil bei h = 3 im Gitter 4×4 0,25 bis 0,64 (Entfernung 0,25 bis 0,38, Verzögerung 0,46 bis 0,64) | `test_gier_bei_h_3…`, `test_gier_bei_h_1…`, `test_gier_trifft_das_optimum…` |
| Ist B immer die schwächste Regel? | Nein: in 26 von 32 Zellen (Familien mit Super-Terminals, h ≥ 2) ist B die schwächste der vier Regeln B, S, A, G, nicht in 6 (Gitter 4×4 und 5×5, Entfernung: bei h = 3 ist A schwächer, bei h = 2 in drei Zellen A oder S). Die Zufallsregel R zählt hier nicht mit: B liegt in 28 von 32 Zellen über ihr, nur in den 4 Zellen des Hub-Netzes darunter. Die 32 Zellen sind Instanzsätze derselben Konfigurationen, keine 32 unabhängigen Fälle | `test_betweenness_ist_nicht_ueberall…` |
| Hängt das an der Terminalwahl? | Gitter 4×4, Verzögerung, (k, h) ∈ {(2,1), (2,2), (3,2)}: B holt mit Terminals in den Ecken 0,01 bis 0,08, mit Super-Terminals 0,11 bis 0,31 | `test_terminalwahl_aendert…` |
| Gibt es eine Schwelle? | Ab h = p (Zahl der Straßen des kürzesten Weges) ist der Schaden ganz weg: 160 von 160 Zeilen; das folgt aus der Definition und ist hier nur eine Probe | `test_schwelle_ab_h_gleich_p…`, `test_properties` |
| Gibt es ein Plateau? | Ja: die beste Härtung mit h = 1 bringt im Gitter 4×4 mit Super-Terminals in 0,43 bis 0,83 der Instanzen nichts (mit Terminals in den Ecken bei k = 2 nur in 0,03 bis 0,07), h = 2 in 0,00 bis 0,37 (alle Familien), h = 3 in keiner der 480 gemessenen Instanzen (gemessen nur im Gitter 4×4 mit Super-Terminals und k = 3). Gewinn > 0 gilt genau dann, wenn die Härtung **jeden** besten Angriff trifft, also alle optimalen Angriffsmengen (Eigenschaftstest an der Vollaufzählung). Bei k = 1 ist ein Teil des Plateaus ein Angriff ohne Schaden (0,05 bis 0,08), im Gitter 4×4 mit Super-Terminals bei k = 2 keiner | `test_beste_haertung_ohne_wirkung…`, `test_plateau_der_besten…`, `test_properties::test_gewinn_groesser_null…` |
| Wächst der Zugewinn je Härtung bis h = p? | Der größte Zugewinn liegt in 8 von 8 Kurven bei h = p, **aber nicht monoton**: Gitter 4×4, Entfernung, k = 2: 0,55 / 0,75 / 5,10 / 0,20 (steigt bis h = 3); Gitter 5×5: 0,80 / 0,40 / 0,60 / 4,00 (fällt von h = 1 auf 2). Die 8 Kurven stammen aus nur zwei Instanzsätzen (20 Gitter-4×4- und 10 Gitter-5×5-Instanzen); k und Angriffsart wechseln, die Instanzen nicht | `test_groesster_zugewinn…`, `test_plateau_bei_h_1_und_zugewinn…` |
| Verzögern oder Entfernen? | Mittlerer Gewinn des Optimums bei k = 2, h = 2: Gitter 4×4 Verzögerung 2,46 gegen Entfernung 1,88 (deutlich, 240 Instanzen); Gitter 5×5 1,90 gegen 1,77 und Hub-Netz 2,93 gegen 3,20: der Unterschied liegt innerhalb der Streuung (je 30 Instanzen), die Reihenfolge im Hub-Netz ist nicht gesichert. Der ganze Unterschied entsteht im Regime „mild“ (Verzögerung 1 bis 10); im Regime „stark“ (10 bis 40) ist der Gewinn beider Arten in allen drei Familien gleich | `test_entfernen_gegen_verzoegern…` |
| Schadet Härten (Braess)? | Ohne Härtungskosten (HC = 0): 0 von 60 Instanzen (folgt aus der Definition). Mit Mehrkosten HC je gehärteter Straße im Normalbetrieb schaden B, S und A: bei HC = 1 in 0,20 / 0,05 / 0,03, bei HC = 8 in 0,50 / 0,73 / 0,77 der 60 Instanzen (Gitter 4×4, Verzögerung, k = 2, h = 1), mit HC in jedem Schritt wachsend (das folgt, weil die gewählten Härtungsmengen von B, S und A nicht von HC abhängen). Das Optimum ist nie schlechter als nichts zu härten (die leere Härtung ist erlaubt); die Gier war es in diesen 60 Instanzen bei keinem HC, kann es aber sein: im Lehrnetz bei HC = 3 sind alle sechs Einzelhärtungen schlechter als nichts zu härten, auch die gierige Wahl. Das ist kein Braess-Effekt (kein überlastungsabhängiger Fluss) | `test_haertungskosten_null…`, `test_verdicts::test_hc_lehrnetz…` |
| Zeilenerzeugung gegen Aufzählung? | Gleicher Wert in 264 von 264 Läufen (22 Zellen). Master-Aufrufe (Median je Zelle) 2,0 bis 6,0, höchstens 13, gegen 24 bis 15 180 Härtungsmengen; in Sekunden (Messung des Erzeugerrechners, nur zur Information) ist die Zeilenerzeugung in 5 von 22 Zellen **langsamer**, alle bei h ≤ 2. Verglichen nur gegen die Aufzählung, nicht gegen eine Dualisierung | `test_zeilenerzeugung…`, `test_in_sekunden…` |
| Gleichstände? | Anteil der Instanzen, in denen Rang h und h + 1 der Betweenness gleich sind: 0,00 bis 0,13 je Zelle; bester Angriff mehrdeutig (mindestens zwei inklusionsminimale Mengen): 0,20 bis 0,97 der Instanzen | `test_gleichstaende…` |
| A (bester Angriff als Härtung) | k = 1, h = 1: exakt (1,00 in allen 16 Zellen). k = 2, h = 1: Gitter 4×4 mit Super-Terminals 0,72 bis 0,87 (mit Ecken 0,98), Gitter 5×5 0,88 bis 0,93 (ein Instanzsatz mit 30 Instanzen je Angriffsart), Hub-Netz 1,00 | `test_a_bei_k_1_h_1…` |

### Das Lehrnetz mit drei Wegen (Handrechnung, `handbeispiel_ausgabe.txt`)

L0 = 4. Verzögerung: L\* ohne Härtung für k = 0 bis 3: 4, 4, 6, 14; Entfernung: 4, 4, 6, ∞. Mit k = 2 ändert **jede** einzelne Härtung nichts (Plateau); die beiden ganz gehärteten Wege 1 und 2 geben 4 (Gewinn 2), 13 der 15 Paare lassen es bei 6. Betweenness 5/2 für die vier Kanten der kurzen Wege, 2 für die beiden langen: ein Vierer-Gleichstand, den allein der Zufalls-Seed entscheidet. Mit Entfernung und k = 3 (absichtlich k = λ) ist L\* nach h = 1 immer ∞, nach h = 2 endlich nur für 3 von 15 Paaren (ein ganzer Weg).

## Befunde und Korrekturen gegenüber dem Plan

Die Zahlen des Plans stammen aus der Vormessung (andere Zufalls-Seeds, kleinere Raster); im Bau wurde **alles neu gemessen**, und diese Abweichungen stehen fest:

* **Betweenness im Hub-Netz** „höchstens 2 %“ im Plan, gemessen bis 0,03 (h ≥ 2).
* **B nicht die schwächste Regel:** Plan „2 von 38 Zellen“; gemessen 6 von 32 (anderer Zuschnitt der Zellen: nur Familien mit Super-Terminals und h ≥ 2, dazu das Gitter 5×5 mit Entfernung).
* **Einzelschaden im Gitter 4×4:** Plan 30 bis 86 %, gemessen 26 bis 91 %. **Gier bei h = 3:** Plan 24 bis 45 %, gemessen 25 bis 64 %.
* **Zugewinn je Härtung:** Plan (4×4, Entfernung, k = 2) 0,70 / 1,00 / 3,75 / 0,50 gegen gemessen 0,55 / 0,75 / 5,10 / 0,20; 5×5 Plan 1,30 / 0,60 / 0,50 (abnehmend, nur h ≤ 3) gegen gemessen 0,80 / 0,40 / 0,60 / 4,00 mit h = 4 = p. Die Kernaussage wird deshalb nicht „steigt bis h = p“, sondern: der große Sprung liegt bei h = p (in 8 von 8 Kurven), davor verläuft die Kurve je Zelle verschieden.
* **A bei k = 2, h = 1:** Plan „Gitter 0,50 bis 0,84, Hub 0,99“, gemessen Gitter 4×4 0,72 bis 0,87, Gitter 5×5 0,88 bis 0,93, Hub-Netz 1,00.
* **Terminalwahl:** Plan „Ecken 3 bis 5 %, Super 29 bis 37 %“ (B), gemessen Ecken 0,01 bis 0,08, Super 0,11 bis 0,31 (je mehrere Instanzsätze). Die Richtung bleibt, der Abstand ist kleiner.
* **Härtungskosten:** Plan HC = 3: B 25 %, S 23 %, A 20 %; gemessen HC = 3: B 0,32, S 0,30, A 0,32. Der Plan hielt B, S und A für nicht unterscheidbar; bei HC = 8 liegt B (0,50) deutlich unter S und A (0,73 und 0,77), bei HC = 1 liegt B (0,20) über S und A (0,05 und 0,03). Eine Rangfolge der drei Regeln wird nicht behauptet, nur das Wachsen mit HC.
* **Fehlerfinder:** Die absichtlich falsche Verzweigung weicht in 8 von 24 (Verzögerung) und 6 von 24 (Entfernung) Netzen ab; im Plan waren es 2 von 24 (Gegenlesen C7).
* **Preset „Gitter 5×5“:** `h = 3 liegt unter der Zahl der Wegkanten` – geprüft im Test (`test_presets`).
* **Live-Optimum:** nicht per Aufzählung (Gitter 5×5 mit k = 3 und h = 3 brauchte auf dem Rechner der Messung rund 8 s), sondern mit der Zeilenerzeugung (auf dem Rechner der Messung unter 1 s je Aufruf; Zeiten sind kein Testgegenstand); die Aufzählung läuft live nur zum Beleg, solange C(m, h) ≤ 2 500.
* **Reihenfolge und Zählung des Gegenlesens** (Plan 5) steht Punkt für Punkt in `bilevel-planung/BAU-05.md`.

## Ehrliche Grenzen

* **Annahmen:** Gehärtete Straßen sind unangreifbar und kosten nichts extra (nur Experiment 5 lässt Mehrkosten zu); die Störung sieht die Härtung und rechnet ihren besten Angriff neu; der Verkehr fährt den kürzesten Weg, **keine Überlastung**, also kein Braess-Effekt im üblichen Sinn.
* **Nicht gemessen:** Netze über 46 Straßen, k ≥ 4, h ≥ 5, Entfernung mit Trennung außer im Lehrnetz, andere Kostenspannen, andere Hub-Netze. „Nicht gemessen“ heißt nicht „kein Fall“.
* **Eine verwandte Fassung der Frage ist laut Literatur sehr schwer (Worst Case); auf diesen kleinen Netzen rechnet die Demo ihre Fassung exakt.** Das dreistufige Modell Schützen – Angreifen – Betreiben (Defender-Attacker-Defender) für kritische Infrastruktur beschreiben Brown, Carlyle, Salmerón, Wood, „Defending critical infrastructure“, Interfaces 36(6), 2006, S. 530–544. Boggio Tomasaz, Carvalho, Cordone, Hosteins, Math. Oper. Res. 51(3), 2026, S. 2445–2467 (frei als arXiv:2406.01756v3), zeigen in Satz 4.1: Für kürzeste Wege mit Härtung auf **gerichteten** Netzen mit Härtungskosten 1 je Kante und **beliebigen** Angriffskosten ist die Entscheidungsfrage Σ₂ᵖ-vollständig. Der Fall dieser Demo (ungerichtet, Kosten 1 auf beiden Seiten) ist damit nicht entschieden; den Fall mit Einheitskosten auf beiden Seiten nennt der Ausblick der Arbeit als offen. Das ist eine Worst-Case-Aussage über wachsende Instanzen; aus diesen Messungen lässt sie sich weder ablesen noch widerlegen.
* **Nachbarn:** `haertung-demo` (Härten durch zusätzliche oder umgehängte Kanten, Kennzahlen R, α\*, β_c; dort werden feste Angriffsregeln auf dem gehärteten Netz neu angewendet, ein bester Angriff wird nicht gesucht), `zusammenhang-verstaerken-demo`, `robustheit-demo`, `routenresilienz-demo`. Keine Neuheitsbehauptung.
* **Nicht geprüft:** die Darstellung im Browser (kein Browser-Lauf in dieser Fassung), die Rechenzeit in der Streamlit Community Cloud (lokal höchstens 1,6 s je Analyse und je Budgetkurve in 48 gemessenen Einstellungen). Die Tabellen sind ganzzahlig und plattformfest gebaut, `tools/hga_make_tables.py --check` rechnet Stichproben nach.

## Welche Zahl wird wo geprüft

Jede Zahl der Abschnitte „Befunde“ und „Netzfamilien“ steht in `tests/test_claims.py` (Zeilen aus `hga_tables.json`, Bänder), `tests/test_graph.py` (Kantenzahl, Kosten), `tests/test_handbeispiel.py` und `tests/test_presets.py` (Lehrnetz und Presets, feste Instanzen). Die Texte der App (Verdikte) sind reine Funktionen, jede Zahl darin prüft `tests/test_verdicts.py` an von Hand gesetzten Zeilen. Dass die Tabellen nachrechenbar sind, zeigt `tests/test_tables.py`.

## Verifikation

* **Kern gegen unabhängigen Rechenweg:** Angriff gegen Vollaufzählung mit Bellman-Ford (Verzögerung und Entfernung, auch mit gehärteten Straßen), Menger-Zusammenhang gegen networkx, Betweenness gegen networkx und gegen Handrechnung (mit Permutationstest: dieselben Rangfolgen bei umnummerierten Straßen), Zeilenerzeugung gegen Aufzählung (auch Status ≠ 0 per Monkeypatch, `mip_rel_gap = 0` per Spion), absichtlich falsche Verzweigung wird gefunden (Fehlerfinder).
* **Eigenschaften:** Gewinn > 0 genau dann, wenn die Härtung jeden besten Angriff trifft; ganz gehärteter Weg gibt L\* = L0; ein größeres Budget ist nie schlechter; Obermengen sind nie schlechter; k < λ trennt nie; Regeln bei gleichem Zufalls-Seed gleich, bei anderem verschieden; jedes Regelpaar unterscheidet sich irgendwo (kein toter Zweig).
* **Randfälle:** h = 0, h = m, k = 0, k = λ (∞), alle Straßen verboten, getrenntes Netz, effektives k, Gleichstand an der Schnittstelle.
* **Presets, Layout, Oberfläche:** Presets in der Seitenleiste, aktives Preset hervorgehoben, jede Änderung eines Reglers hebt die Markierung auf; AppTest für jeden Button, jeden Regler an Minimum und Maximum, jede Auswahl, Permalink mit unzulässigen Werten, Footer.
* **Laufzeit-Importe:** `tests/test_runtime_imports.py` (SciPy steht in `requirements.txt`, networkx nur in `requirements-dev.txt`).
* **Anzahl:** 210 Tests (`pytest tests -q`, `OMP_NUM_THREADS=1`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Experimente 1 bis 6, Annahmen, Formulierung |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden (Streamlit Cloud) |
| `hga_rng.py` | SplitMix64 (unveränderte Kopie der Vorlage, Hash im Test) |
| `hga_graph.py` | Netzfamilien, Instanzen, Kantenzusammenhang |
| `hga_attack.py` | exakter Angriff (Verzweigung), Einzelschaden |
| `hga_harden.py` | Regeln B, S, A, G, R, Betweenness, Aufzählung des Optimums |
| `hga_rowgen.py` | Zeilenerzeugung (MILP mit scipy) |
| `hga_measure.py` | Messzeilen, Messpläne, Auswertung der Raster |
| `hga_evaluation.py` | Analyse einer Instanz, Verdikte der Live-Experimente |
| `hga_verdicts.py` | Tabellen und Verdikte der eingefrorenen Raster, Textbausteine |
| `hga_constants.py` | Regler-Grenzen, Netzfamilien, Farben, Presets |
| `hga_presets.py` | Permalink (Begrenzen), Presets in der Seitenleiste, Zufalls-Seed-Button |
| `hga_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `hga_layout.py` | Fester Kopf (Stylesheet) |
| `hga_tables.json` | eingefrorene Raster (ganze Zahlen) |
| `handbeispiel_ausgabe.txt` | Ausgabe des Handbeispiels mit drei Wegen |
| `tools/hga_make_tables.py` | Erzeuger und Prüfer der Raster (`--build`, `--check`) |
| `tools/hga_handbeispiel.py` | Erzeuger der Handbeispiel-Ausgabe |
| `requirements.txt` | Laufzeit: Streamlit, NumPy, Plotly, SciPy |
| `requirements-dev.txt` | Laufzeit plus pytest und networkx |
| `tests/` | Orakel- und Eigenschaftstests, Handbeispiel, Claims, Tabellen, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Dualisierung** der inneren Aufgabe (als Vergleich zur Zeilenerzeugung): nicht gebaut; der Vergleich der Zeilenerzeugung steht nur gegen die Aufzählung.
* **Dreiebenen-Spiel mit Betreiber** (Defender-Attacker-Defender mit Reaktion des Betreibers): ein eigenes Stück der Linie.
* **Überlastungsabhängige Kosten** (Braess im eigentlichen Sinn), größere Netze, reale Straßendaten.
* **Härtung mit Budget in Kosteneinheiten** statt nach Anzahl.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
OMP_NUM_THREADS=1 pytest tests/ -v
python tools/hga_make_tables.py --check     # Stichprobe der Raster nachrechnen (rund eine Minute)
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).

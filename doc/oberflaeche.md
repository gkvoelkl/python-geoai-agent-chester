# Die Oberfläche

Chesters eigene Weboberfläche zeigt, **was im Cache liegt und wie es entstanden ist**: die
Daten, die Prompts, die sie geholt oder berechnet haben, die Karten, die mehrere Daten
bündeln — als Karte, in 3D, als Tabelle und als Graph. In der Mitte chattest du mit Chester.

```bash
./start.sh               # Chester + Oberfläche, öffnet http://127.0.0.1:8800
./start.sh --code        # mit Chester-Code (auch --team)
./start.sh --agent --code  # beide, um im Chat zwischen ihnen zu wechseln
./start.sh --dashboard   # das bisherige SelmaKit-Dashboard (:8501) statt der Oberfläche
uv run ui.py --open      # nur die Oberfläche — zum Ansehen braucht sie kein Backend
```

Läuft ein Backend oder die Oberfläche schon, nutzt `start.sh` sie mit, statt abzubrechen. Die Oberfläche hört nur auf
`127.0.0.1`; sie ist für den eigenen Rechner gedacht.

![Die Oberfläche: Daten links, der Chat in der Mitte, rechts die Karte der öffentlichen Stellplätze in Regensburg mit Legende](img/oberflaeche.png)

## Das Modell dahinter

Drei Dinge und ihre Beziehungen:

| | |
|---|---|
| **Daten** | ein Layer im Cache — Vektor oder Raster |
| **Prompt** | ein Lauf: die Frage, die Antwort, Agent und Modell; bei Chester-Code die Programme |
| **Karte** | eine Zusammenstellung aus mehreren Daten, so eingefärbt, wie Chester sie gezeichnet hat |

Daten aus einem **Connector** (OSM, BKG, DGM1, WFS …) sind der **Input** eines Prompts, was
er berechnet, ist sein **Output**. Dieselbe Datei kann Output des einen und Input des
nächsten Prompts sein. Die Beziehungen liegen im Cache (`geocache/relations.jsonl`) und
**verschwinden mit ihm**: Läuft eine Datei ab oder wird gelöscht, gehen ihre Beziehungen
mit; ein Prompt ohne Daten und eine Karte ohne Layer verschwinden ebenfalls. Wird der Cache
geleert, ist alles weg. Ein Lauf, der keine Daten erzeugt — eine reine Frage —, taucht
deshalb nicht im Verlauf auf.

## Was du siehst

Die drei Spalten — Daten, Dialog, Anzeige — sind verschieden breit einstellbar: Die Grenzen
dazwischen lassen sich mit der Maus ziehen, ein Doppelklick stellt die Ausgangsbreite
wieder her. Der Browser merkt sich die Breiten.

**Links** die eine Liste: Karten, Input, Output und Daten ohne Prompt (eigene Daten, Läufe
von vor der Aufzeichnung), mit Filter. Jeder Datensatz lässt sich **herunterladen**: ⤓ beim
Überfahren der Zeile oder „Herunterladen" in den Details — so, wie er im Cache liegt, ein
Shapefile als ZIP mit allen Teilen. Der Reiter **Prompts** zeigt die bisherigen Fragen;
ein Klick zeigt alle Daten eines Prompts.

**In der Mitte** der Chat. Oben wählst du Chester, Chester-Team oder Chester-Code; ein
grüner Punkt zeigt, welches Backend läuft. Nach einem Prompt kannst du wechseln — die
Daten teilen sich alle, das Gesprächsgedächtnis nicht: Chester-Code weiß nicht, was du
Chester gefragt hast. Mit ↑ und ↓ holst du frühere Prompts in die Eingabezeile zurück,
wie in einer Shell. Während eines Laufs ist die Auswahl gesperrt; Chester zeigt, dass er
arbeitet, mit Uhr und dem aktuellen Schritt, dazu der **Plan** des Agenten, die Werkzeuge
mit ✓ oder ✗ und ein Knopf **Abbrechen**. Nach dem Lauf lädt die Liste neu und zeigt die
neue Karte oder, ohne Karte, die Ergebnisse des letzten Schritts.

**Details** sind von Anfang an eingeschaltet; `/verbose off` im Chat schaltet sie aus,
`/verbose on` wieder ein, ein bloßes `/verbose` zeigt nur den Zustand. Gezeigt werden zu jedem
Lauf die Werkzeugaufrufe mit Argumenten und Ergebnis zum Aufklappen, das Denken des Modells
und was der Lauf gekostet hat (Dauer, Tokens, Modellaufrufe). Die Oberfläche wertet den
Befehl selbst aus; der Browser merkt sich die Einstellung.

**Rechts** das, was ausgewählt ist — oben Name, Herkunft und der Prompt, aus dem es stammt,
darunter vier Reiter:

- *Karte* — Vektoren in ihrer Farbe oder als Choroplethe mit Legende, wenn Chester sie so
  gezeichnet hat (dieselben Klassen, dieselbe Farbskala). Raster erscheinen als Kacheln;
  Geländemodelle mit **Schummerung** (Licht aus Nordwesten, abschaltbar), und unter dem
  Mauszeiger steht der Wert — gelesen aus der Originaldatei, nicht aus der für die Anzeige
  umgerechneten Kopie. Die Kopie entsteht beim ersten Ansehen einmalig (beim DGM1 von
  Regensburg rund 20 s) und liegt mit im Cache.
  Kleine Flächen (unter 300 m, etwa Gebäudegrundrisse) bekommen bis Zoomstufe 15,5 einen
  Marker in ihrer Mitte, damit sie in der Stadtübersicht nicht verschwinden.
- *3D* — dieselbe Karte, geneigt. Liegt für das Gebiet ein **LoD2-Stadtmodell** im Cache
  (die `.cityjson`, die `fetch_cityjson` holt), stehen die Gebäude als echte Schalen da —
  Wände grau, Dächer rot, mit Dachform —, gezeichnet mit three.js auf der Grundkarte, jedes
  Gebäude auf Höhe 0 (die Karte hat kein Gelände). Zeigt die Auswahl Grundrisse mit
  `gml_id`, erscheinen genau deren Schalen. Gebäude ohne Schale werden aus ihrer
  Höhenspalte (`measured_height`, `height`) als Quader hochgezogen, und die Karte sagt, wie
  viele das sind. Ohne Modell und ohne Höhenspalte bleibt alles flach.

  ![Der 3D-Reiter: Gebäude an der Maximilianstraße in Regensburg, LoD2-Schalen mit Dachform neben hochgezogenen Grundrissen; der Hinweis oben nennt beide Zahlen](img/oberflaeche-3d.png)

- *Tabelle* — die Attribute; bei einer Karte mit mehreren Layern ein Reiter je Layer. Eine
  Zeile und ihr Objekt auf der Karte sind verknüpft: Was du in der Tabelle anklickst, ist
  beim Wechsel auf die Karte hervorgehoben, und umgekehrt.
- *Zusammenhang* — ein Graph: Input → Prompt → Output → Karte, an den Kanten das Werkzeug,
  das den Schritt gemacht hat. Ein Klick wählt aus; die Kette bleibt
  hell, der Rest wird blass. Die Richtung (von links nach rechts oder von oben nach unten)
  wählt die Oberfläche so, dass der Graph im Bereich am größten erscheint; jedes Rechteck
  lässt sich mit der Maus verschieben. Stammt der Prompt von Chester-Code, steht sein
  **Programm** daneben.

  ![Der Zusammenhang: der gewählte Prompt mit seinem Input, den beiden Outputs und den Karten hell, alles andere blass](img/oberflaeche-zusammenhang.png)


Oben rechts öffnet **Einstellungen** die Konfiguration (`.chester/chester.json`) als Text.
Gespeichert wird nur gültiges JSON mit einem Modell; die vorige Fassung bleibt als
`chester.json.bak-ui` liegen, und wurde die Datei inzwischen anderswo geändert, wird nichts
überschrieben. Die Änderung wirkt beim nächsten Start des Backends.

## Grenzen

- **Abbrechen bei Chester-Team** greift erst, wenn das gerade arbeitende Ressort fertig ist
  — ein Ressort ist ein eigener Agent.
- **Karten von Chester-Team**: Welche Layer ein Ressort in eine Karte zeichnet, sieht der
  Orchestrator nicht. Die Oberfläche zeigt dann alle Daten des Laufs und schreibt
  „Layer erschlossen“ dazu.
- **Karten und Prompts aus der Zeit vor der Aufzeichnung** (vor November 2026) haben keine
  Einfärbung und keine gespeicherte Antwort.
- **Große Layer** werden ab 5000 Objekten gekürzt angezeigt; die Karte sagt es dann.

## Für die Entwicklung

Das Frontend (Svelte 5, TypeScript, MapLibre, Svelte Flow) liegt in
`packages/chester-ui/frontend` und **gebaut** in dessen `dist/` — so braucht nur, wer daran
arbeitet, Node. Nach einer Änderung `npm run build` und `dist/` mit einchecken;
`./check.sh` merkt es sonst (Quell-Hash) und prüft mit installierten Abhängigkeiten auch
die Typen (`svelte-check`). Aufbau und Fallen: Abschnitte `chester/ui/…` in der
[Code-Map](./code-map.md).

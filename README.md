<p align="center">
  <img src="./chester.png" alt="Chester" width="300">
</p>

<h1 align="center">Chester</h1>

<p align="center">
  <b>Ein lokaler, modell-unabhängiger Geo-AI-Agent.</b><br>
  Natürlichsprachige Geo-Anfragen rein — echtes Geoprocessing raus.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/QGIS-4.2%20(optional)-589632?logo=qgis&logoColor=white" alt="QGIS 4.2 (optional)">
  <img src="https://img.shields.io/badge/LLM-Ollama%20oder%20hosted-000000" alt="LLM: Ollama oder hosted">
  <img src="https://img.shields.io/badge/built%20on-SelmaKit-4B8BBE" alt="built on SelmaKit">
  <a href="https://openai.com/index/harness-engineering/"><img src="https://img.shields.io/badge/built%20with-Harness%20Engineering-412991" alt="built with Harness Engineering"></a>
  <a href="https://claude.com/claude-code"><img src="https://img.shields.io/badge/Claude%20Code-D97757?logo=claude&logoColor=white" alt="Claude Code"></a>
  <img src="https://img.shields.io/badge/Region-DACH-blue" alt="Region DACH">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License: MIT">
</p>

<p align="center">
  <a href="#voraussetzungen">Installation</a> ·
  <a href="#ausführen">Ausführen</a> ·
  <a href="./doc/features.md">Fähigkeiten</a> ·
  <a href="./doc/usage.md">Bedienung</a>
</p>

---

> [!WARNING]
> **Lern-Projekt — nicht für den Produktiveinsatz.** Chester befindet sich in
> aktiver Entwicklung und ist ein experimentelles System, um Erfahrungen mit Geo-Agenten zu sammeln. Ergebnisse können fehlerhaft sein und sollten überprüft werden; verwende Chester **nicht** als produktives System.

<p align="center">
  <img src="./doc/img/oberflaeche.png" alt="Chesters Oberfläche: links die Daten im Cache, in der Mitte der Chat mit einer Anfrage nach öffentlichen Stellplätzen in Regensburg, rechts die Karte mit dem Ergebnis" width="820">
  <br><sub><em>Chesters Oberfläche: eine natürlichsprachige Anfrage in der Mitte, rechts das Ergebnis als Karte — links alles, was im Cache liegt.</em></sub>
</p>

## Chester ist **Geo-AI-Agent**, der natürlichsprachige Geo-Anfragen in echte Landkarten verwandelt


### Chester entdeckt Daten
Aus OpenStreetMap (osmnx/Overpass), STAC-Satellitenkatalogen, Open-Data-Portalen
(CKAN) und OGC-WFS — dazu amtliche Statistik (Wikidata/Eurostat/World Bank) mit
BKG-Grenzen für Choroplethen sowie offene LoD2-Gebäude, 1-m-Terrain, amtliche
Luftbilder (DOP, 10–20 cm), GTFS-Fahrpläne und LiDAR, für Deutschland wie für die
Schweiz und Österreich.

### Chester analysiert Geo-Daten
Vektor- und Rasteranalyse, Puffer, Verschneidung, Zonalstatistik, Terrain
(Slope/Aspect) und Netzwerk-Isochronen — und er erkennt Wasser bzw. Vegetation aus
Satellitenbildern über NDWI/NDVI. Der Rechenkern ist **GeoPandas, rasterio und
networkx**; für diese Analysen braucht Chester kein QGIS.

### Chester führt zusätzlich QGIS-Algorithmen aus — wenn QGIS da ist
Über die `qgis_process`-Kommandozeile stehen dann rund 760 GIS-Algorithmen bereit
(QGIS-eigene sowie GDAL/GRASS/PDAL). Das Sprachmodell wählt und ruft sie selbst auf;
QGIS läuft dabei unsichtbar im Hintergrund, sauber getrennt vom Agenten. **QGIS ist
optional** — fehlt es, sind diese Werkzeuge nicht da, der Rest von Chester bleibt
vollständig (siehe [Voraussetzungen](#voraussetzungen)).

### Chester rendert interaktive Karten
Ergebnisse werden zu interaktiven HTML-Karten — auch als wertklassifizierte
Choroplethen —, und Chesters Oberfläche zeigt sie neben dem Chat, ebenso als Tabelle.

<p align="center">
  <img src="./doc/img/choropleth.png" alt="Wertklassifizierte Choroplethe, z. B. Bevölkerung pro Gemeinde" width="760">
</p>

### Chester öffnet Daten live in einem **QGIS-Desktop**-Fenster
Für die volle interaktive Erkundung öffnet Chester die Ebenen in einer lokalen
QGIS-Desktop-App und steuert sie live — ohne Plugin, ohne Zusatz-Abhängigkeiten; ein
bereits laufendes QGIS wird wiederverwendet. Setzt eine QGIS-Installation voraus.

### Chester erstellt einfach 3D-Stadtmodelle
Aus offenen LoD2-Modellen baut Chester CityJSON (reines Python, **kein Java**) und
zeigt die echten Dächer im Browser (three.js), im 3D-Reiter seiner Oberfläche oder live in
einer QGIS-3D-Ansicht.

<p align="center">
  <img src="./doc/img/buildings-3d.png" alt="3D-Gebäude (LoD2) im Browser mit three.js" width="760">
</p>

### Chester arbeitet mit Punktwolken und Fahrplänen
LiDAR-Punktwolken (COPC/EPT) lassen sich in 2D und 3D ansehen; GTFS-Fahrpläne werden
zu Haltestellen- und Linien-Ebenen mit Service-Qualität (Takt, Abfahrten pro Tag).

<p align="center">
  <img src="./doc/img/pointcloud-gtfs.png" alt="LiDAR-Punktwolke in 3D, nach LAS-Klasse eingefärbt (Boden, Vegetation, Gebäude, Wasser)" width="760">
</p>

### Chester versucht, seine Ergebnisse zu prüfen
Weil ein Geo-Ergebnis objektiv richtig oder falsch ist, ist die Validierung eine
Pflichtphase in der Agent-Schleife: Chester prüft vor der Ausgabe CRS, Fläche und
Plausibilität — und korrigiert sich, wenn etwas nicht zusammenpasst.

### Chester ist dafür da, zu lernen wie ein praxistauglicher Geo Ai Agent arbeiten könnte
Die Erfahrungen und das praktische Ausprobieren stehen im Vordergrund, nicht die Entwicklung eines Produktes.
Die Leitfrage dahinter lautet **nicht „Modell oder Werkzeuge?", sondern: wie weit
trägt ein sorgfältig gebauter Werkzeugkasten ein kleines lokales Modell?** Chester
ist der Versuchsaufbau dazu, und er zerlegt die Frage in zwei Achsen, auf denen sich
jeweils **nur ein Faktor** bewegt: dieselben Aufgaben, derselbe Werkzeugkasten,
einmal lokal und einmal mit einem gehosteten Frontier-Modell (die Modellachse) —
und später dasselbe lokale Modell einmal mit und einmal ohne Führung (die
Werkzeugachse). Wie sich das messen lässt, steht in
[`doc/tool-compensation.md`](./doc/tool-compensation.md) — ein Versuchsplan mit einem
Vorversuch im Rücken, noch kein Ergebnis.

Gemessen an der Autonomiestufen-Leiter von Li, Ning et al. (2025, *Annals of GIS*) ist
Chester ein **data-aware System (Stufe 3) mit einem Fuß in Stufe 4**, betrieben auf der
`local scale` — es beschafft und beurteilt seine Daten selbst und prüft sein Ergebnis
erzwungen, iteriert aber nicht darauf. Welche Belege diese Einordnung trägt und wo sie
endet, steht in [`doc/einordnung.md`](./doc/einordnung.md).

Geprüft wird auf **vier Test-Leveln**, die sich nicht durch die Größe der Aufgabe
unterscheiden, sondern dadurch, *wer* geprüft wird: Unit-Tests (der Code, ohne Modell) ·
Mikro-Geo-Tasks (das Modell an einer einzelnen Operation, Sollwert exakt) ·
Prompt-Benchmarks (die ganze Aufgabe, live, mit Judge) · Dialogtests (das Gespräch über
mehrere Züge). Details in [`doc/test-levels.md`](./doc/test-levels.md).

> **Anwendungsschwerpunkt Deutschland — nutzbar im ganzen DACH-Raum.** Chesters
> *autoritative* Datenschicht ist am dichtesten für Deutschland (LoD2/DGM nach
> Bundesland, BKG-Grenzen und AGS-Schlüssel, Gemeindestatistik). Für **Schweiz und
> Österreich** gibt es eigene amtliche Datenquellen (swisstopo · Statistik Austria /
> BEV / Wien); eine eingebaute Länder-Automatik (`region_profile`) erkennt das Gebiet
> und wählt selbst die richtige Quelle und das passende Koordinatensystem (DE 25832/33 ·
> CH 2056 · AT 31287). Deutschland bleibt der Schwerpunkt (die Datenlage macht es so);
> die CH/AT-Quellen kommen ergänzend hinzu und sind außerhalb ihres Gebiets einfach
> inaktiv. Die globalen Werkzeuge (OSM/STAC/Geocoding/World Bank) funktionieren überall.

## Voraussetzungen

Chester braucht zwei Dinge:

- das Projekt-Werkzeug **uv**,
- und ein **Sprachmodell (LLM)** — das ist der KI-Motor, der deine Anfragen in
  Tool-Aufrufe übersetzt.

**QGIS ist optional.** Der Rechenkern liegt in GeoPandas, rasterio und networkx und
kommt mit `uv sync` mit: Zuschnitt, Verschneidung, Puffer, Rasterstatistik,
Hangneigung, Erreichbarkeit im Netz. Wer QGIS installiert, bekommt zusätzlich den
Katalog aus rund 760 Algorithmen (`qgis_search`/`qgis_run`), den PyQGIS-Notausgang und
die Live-Steuerung des QGIS-Desktops. Fehlt es, sind diese Werkzeuge nicht da —
Chester läuft trotzdem vollständig. Für Senken füllen und Abflussakkumulation braucht
es **GRASS** (eigene Installation, ohne QGIS nutzbar).

Das Sprachmodell läuft entweder lokal über **Ollama** oder über einen gehosteten
Anbieter (dann genügt ein API-Key). Alle Komponenten laufen unter macOS, Windows und
Linux:

| Programm | Bezug | Hinweis |
|---|---|---|
| **QGIS** (LTR, *optional*) | [qgis.org/download](https://qgis.org/download/) | Installer für macOS, Windows und Linux — die **LTR**-Variante wählen. `qgis_process` ist im Paket enthalten; auf macOS wird das App-Bundle automatisch gefunden, sonst mit `CHESTER_QGIS_PROCESS_BIN` / `CHESTER_QGIS_APP` überschreiben. |
| **uv** | [docs.astral.sh/uv](https://docs.astral.sh/uv/) | macOS/Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` · Windows (PowerShell): `irm https://astral.sh/uv/install.ps1 \| iex`. Auch via Homebrew, pipx oder winget. |
| **Python 3.13** | über uv: `uv python install 3.13` | Bringt uv selbst mit — separat i. d. R. nicht nötig. Andernfalls [python.org/downloads](https://www.python.org/downloads/). |
| **Ollama** (führt Sprachmodelle lokal aus) | [ollama.com/download](https://ollama.com/download) | App/Installer für alle drei OS; läuft auf `http://localhost:11434`. Ein **tool-fähiges** Modell ziehen — eines, das zuverlässig Werkzeuge aufrufen kann (darüber steuert Chester sein gesamtes Geoprocessing). Empfehlung: `ollama pull gemma4:26b` (~17 GB, braucht ≥ 32 GB RAM) — kompakte, saubere Antworten und verlässliches Tool-Calling; auf Apple Silicon ist der `gemma4:26b-mlx`-Build schneller. Alternative: `qwen3.5:35b-a3b-coding-nvfp4`. Modelle: [ollama.com/library](https://ollama.com/library). |

Statt Ollama genügt auch ein **gehosteter Anbieter** (nur ein API-Key nötig):
[Anthropic Console](https://console.anthropic.com/) ·
[OpenAI Platform](https://platform.openai.com/) ·
[Google AI Studio](https://aistudio.google.com/) (Gemini).

## Installation

Ein einziger Befehl richtet alles ein:

```bash
./install.sh
```

Das Skript führt dich Schritt für Schritt durch die Einrichtung und kann gefahrlos
mehrfach laufen (es macht nichts doppelt). Es

1. prüft, ob **uv** installiert ist, und installiert es bei Bedarf;
2. lädt mit `uv sync` alle benötigten Python-Pakete;
3. legt den lokalen Arbeitsordner `.chester/` an — mit der Konfigurationsdatei
   `chester.json` und den Textdateien, die Chesters Persönlichkeit und Verhalten
   festlegen (`SOUL.md`, `IDENTITY.md`, `USER.md`); die kannst du bearbeiten, um
   Chester anzupassen;
4. sucht deine QGIS-Installation;
5. fragt, welches Sprachmodell du nutzen möchtest, und richtet es fertig ein — bei
   einem **gehosteten Anbieter** (Anthropic/OpenAI/Google) speichert es deinen
   API-Key in einer lokalen `.env`-Datei; bei **Ollama** prüft es, ob es läuft, und
   bietet an, das Modell herunterzuladen.

Ohne Rückfragen (nimmt Ollama als Standard):

```bash
./install.sh --yes
```

Anbieter und Modell direkt vorgeben:

```bash
./install.sh --provider anthropic --model claude-sonnet-5
```

`./install.sh --help` zeigt alle Optionen.

### Sprachmodell wechseln

`./install.sh` fragt danach — später wechseln geht in `.chester/chester.json` unter
`model.model`, im Format `anbieter/modell`:

- `ollama/…` — ein lokales Modell über Ollama (Standard),
- `local/…` — ein lokales Modell hinter einem anderen OpenAI-kompatiblen Server, etwa
  **llama.cpp**; dazu `model.base_url` auf dessen Adresse setzen (z. B.
  `"http://localhost:9931/v1"`). Nicht `ollama/…` gegen llama.cpp — jeder Lauf bricht
  dann mit „Exceeded maximum output retries“ ab,
- `anthropic/…`, `openai/…`, `google/…` (auch `gemini/…`) — ein gehosteter Anbieter.

Sieht das Hauptmodell keine Bilder (z. B. ein llama.cpp-Modell ohne `mmproj`), prüft
das Modell in `model.vision_model` die Karten — Chester leitet das selbst um.

Beispiele: `"ollama/gemma4:26b"` (Empfehlung; auf Apple Silicon `"ollama/gemma4:26b-mlx"`),
`"ollama/qwen3.5:35b-a3b-coding-nvfp4"`, `"anthropic/claude-sonnet-5"`,
`"openai/gpt-5.6-terra"`, `"google/gemini-3.6-flash"`.

Ein gehosteter Anbieter braucht einen API-Key. Lege ihn in einer Datei `.env` im
Projektordner ab — je nach Anbieter als `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` oder
`GOOGLE_API_KEY`; Chester liest sie beim Start automatisch, und sie wird nicht ins
Git aufgenommen. (`./install.sh` nimmt dir diesen Schritt ab.)

**Bei einem Anthropic-Modell gilt zusätzlich `model.max_tokens`** (Vorgabe 32000).
Der Wert deckelt **Denken und Antwort zusammen**; ohne ihn greift die kleine
Vorgabe der Bibliothek, und ein langer Werkzeuglauf bricht ab, *bevor* die erste
Zeile Antwort entsteht. Wer kürzere Antworten und weniger Kosten will, setzt ihn
herunter — wer sehr lange Ausgaben braucht, herauf.

## Ausführen

```bash
./start.sh
```

Das startet Chester und öffnet seine Oberfläche unter `http://127.0.0.1:8800` im Browser.
In der Mitte chattest du mit Chester; links stehen alle Daten im Cache, getrennt nach Input
(aus Connectoren) und Output (von Prompts berechnet), die Karten, die mehrere Daten
bündeln, und die bisherigen Prompts — jeder Datensatz lässt sich dort herunterladen; rechts
siehst du das Gewählte als Karte, in 3D, als Tabelle oder im Zusammenhang als Graph. Im
Hintergrund laufen zwei Teile: das Agent-Backend (Port `:8000`) und die Oberfläche. `Strg-C` beendet beides; läuft das Backend schon, wird es mitbenutzt. Was die
Oberfläche alles zeigt: [`doc/oberflaeche.md`](./doc/oberflaeche.md).

```bash
./start.sh --code        # mit Chester-Code (auch --team)
./start.sh --agent --code  # beide, um im Chat zwischen ihnen zu wechseln
./start.sh --dashboard   # das bisherige SelmaKit-Dashboard (:8501) statt der Oberfläche
./start.sh --no-open     # ohne den Browser zu öffnen
uv run ui.py --open      # nur die Oberfläche — zum Ansehen des Caches braucht sie kein Backend
```

## Ansicht in QGIS Desktop

Für die volle interaktive Erkundung — alle Objekte, Attributtabelle, native
Darstellung, auch bei sehr großen Ebenen — kann Chester die Daten zusätzlich in der
**QGIS-Desktop-App auf deinem Rechner** öffnen. Bitte ihn einfach, „das in QGIS zu
öffnen", oder tippe `/qgis`, um die Ebenen der zuletzt erzeugten Karte anzuzeigen.
Chester öffnet dann ein QGIS-Fenster, lädt die Ebenen, **zoomt auf die Daten** (nicht
auf die ganze Welt — die OSM-Basiskarte bleibt beim Zoom außen vor), macht bei Bedarf
Screenshots oder speichert ein QGIS-Projekt — **ohne dass du ein Plugin installieren
musst**; ein bereits geöffnetes QGIS wird weiterverwendet. Das funktioniert nur lokal,
weil es ein echtes Fenster auf deinem Rechner öffnet. Details:
[`doc/qgis-bridge.md`](./doc/qgis-bridge.md).

<p align="center">
  <img src="./doc/img/qgis-desktop.png" alt="Von Chester geöffnetes QGIS-Desktop mit geladenen Layern" width="820">
  <br><sub><em>Live in QGIS Desktop: Stadtgebiet Regensburg, 500-m-Einzugszonen um Schulen und die Schulpunkte auf der OSM-Basiskarte.</em></sub>
</p>

## Technik
- **Agent-Framework:** [SelmaKit](https://github.com/gkvoelkl/python-selmakit) (auf Pydantic-AI)
- **GIS-Rechenkern:** **GeoPandas**, **rasterio** und **networkx** — reines Python, kommt mit `uv sync` mit
- **GIS-Katalog (optional):** eine lokale **QGIS**-Installation über die `qgis_process`-Kommandozeile (~760 Algorithmen); für Hydrologie zusätzlich **GRASS**
- **Sprachmodell (LLM):** standardmäßig **Ollama** (lokal); per Konfiguration auf ein anderes Modell umstellbar (lokal oder gehostet)

## So funktioniert's

Chester steckt jede Anfrage in eine Agent-Schleife: **verstehen → planen → Werkzeuge
aufrufen → validieren → ausgeben**. Das Sprachmodell entscheidet dabei selbst, welche
Analyse-Werkzeuge und Daten-Connectoren es braucht; vor der Ausgabe versucht Chester,
jedes Ergebnis auf geometrische Korrektheit zu prüfen (CRS, Fläche, Plausibilität).

```mermaid
flowchart LR
  U["🗣️ Geo-Anfrage<br/>(natürliche Sprache)"] --> A
  subgraph Chester
    direction LR
    A["🧠 Agent<br/>Sprachmodell (LLM)"] -->|wählt &amp; ruft Werkzeuge auf| T["🛠️ Werkzeuge"]
    T --> C["Rechenkern<br/>GeoPandas · rasterio · networkx"]
    T --> Q["QGIS <i>optional</i><br/>(qgis_process)"]
    T --> D["Daten-Connectoren<br/>OSM · STAC · LoD2 · GTFS …"]
    C --> V{"✅ Validierung<br/>CRS · Fläche · Plausibilität"}
    Q --> V
    D --> V
    V -->|nicht plausibel| A
  end
  V -->|ok| M["🗺️ Karte · 3D · Datensatz"]
```

### Der Aufbau in fünf Schichten

<p align="center">
  <img src="./doc/img/architektur.png" alt="Chesters Architektur in fünf Schichten mit ihren Paketen: Einstiegspunkte (Anwendung), SelmaKit-Laufzeit, Fähigkeiten (chester-agent, Beobachter aus chester-runtime), reine Kerne (chester-geo-tools), Außenwelt — rechts das Validierungs-Gate und die weiteren Adapter chester-mcp und chester-team" width="920">
</p>

Die Abhängigkeiten zeigen **nur nach unten**: Die reinen Kerne importieren weder
SelmaKit noch die Fähigkeiten. Das ist keine Stilfrage, sondern der Grund, warum
Werkzeuge wie `data.py` ohne den Agentenstapel laufen — und es ist durch Tests
abgesichert, nicht bloß beabsichtigt. Rechts hängt das Validierungs-Gate am Agenten;
findet es einen Mangel, löst es **genau einen** Wiederholungslauf aus.

Seit dem 19.09.2026 liegt diese Schichtung auch als Pakete in einem Repository
(`packages/`, ein uv-Workspace, eine Installation), heute **sechs**: `chester-geo-tools`
(Kerne und Werkzeuge, ohne Agentenabhängigkeit), darüber `chester-runtime` (Chester auf
SelmaKit: Gate, Guards) und als Geschwister `chester-agent`, `chester-mcp`,
`chester-team` (der Multi-Agent, siehe [`doc/chester-team.md`](./doc/chester-team.md))
und `chester-code` (jede Aufgabe ein Programm, siehe
[`doc/chester-code.md`](./doc/chester-code.md)). Wie viele Fähigkeiten und Werkzeuge zur Laufzeit im
Prompt stehen, steht an genau einer Stelle — im Kopf der [Code-Map](./doc/code-map.md),
von einem Test gegen den Code geprüft.

## Entstehung: Harness Engineering

Nicht Chesters Architektur ist hier gemeint, sondern **die Art, wie Chester
entwickelt wird**: nach dem von OpenAI beschriebenen
**[Harness Engineering](https://openai.com/index/harness-engineering/)** — einem
agenten-orientierten Arbeitsmodell, in dem Menschen nicht in erster Linie Code
schreiben, sondern das *Harness* bauen: die Umgebung aus maschinenlesbarer
Dokumentation, verbindlichen Regeln, Tests und automatisierter Prüfung, in der
KI-Coding-Agenten zuverlässig arbeiten können. Die Steuerung bleibt beim Menschen
(Absicht, Architektur, Bewertung), das Schreiben übernehmen die Agenten.

## Weiterführende Dokumentation

| Dokument | Inhalt |
|---|---|
| [`CHANGELOG.md`](./CHANGELOG.md) | Was sich je Version geändert hat |
| [`doc/features.md`](./doc/features.md) | Feature-Tour: Statistik→Choroplethe, Gebäudehöhen/3D, GTFS, LiDAR, Skills |
| [`doc/code-map.md`](./doc/code-map.md) | Modul für Modul: was es tut, welche Entscheidung dahintersteckt |
| [`doc/usage.md`](./doc/usage.md) | Bedienung & Betrieb: Slash-Befehle, GeoCache, Tracing, Tests, Benchmarks, Aufbau |
| [`doc/geodata-concept.md`](./doc/geodata-concept.md) | Datenschicht-Design (GeoConnectors + GeoCache) |
| [`doc/geodata-search.md`](./doc/geodata-search.md) | Amtliche Daten finden, wenn OSM nicht ausreicht |
| [`doc/validation-concept.md`](./doc/validation-concept.md) | Validierungs-Design: Gate, Plausibilität, Redundanz-Checks |
| [`doc/visual-validation.md`](./doc/visual-validation.md) | Visuelle Karten-im-Loop-Prüfung |
| [`doc/qgis-process.md`](./doc/qgis-process.md) | QGIS-CLI-Referenz |
| [`doc/qgis-bridge.md`](./doc/qgis-bridge.md) | Live-QGIS-Desktop-Bridge |
| [`doc/chester-code.md`](./doc/chester-code.md) | Chester-Code: jede Aufgabe ein Python-Programm statt Werkzeug für Werkzeug — Aufbau, Messungen, Vergleich mit dem Agenten |
| [`doc/test-levels.md`](./doc/test-levels.md) | Die vier Test-Level: Unit · Mikro-Geo · Prompts · Dialoge — und was auf welcher Stufe geprüft wird |
| [`doc/agent-test-prompts.md`](./doc/agent-test-prompts.md) | Benchmark-Bank: Kategorien, Rubriken, Judge, Tool-Coverage |
| [`doc/agent-test-dialogs.md`](./doc/agent-test-dialogs.md) | Entwurf: mehrstufige Dialogtests — was ein Einzelprompt nicht prüfen kann |
| [`doc/tool-compensation.md`](./doc/tool-compensation.md) | Wie wichtig sind ausgereifte Tools für lokale Standard-Modelle? — der Versuchsplan |
| [`doc/einordnung.md`](./doc/einordnung.md) | Chester auf der Autonomiestufen-Leiter von Li, Ning et al. (2025) — mit Belegen und Grenzen |

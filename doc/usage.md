# Bedienung & Betrieb

> Wie man Chester betreibt und steuert — Slash-Befehle, Daten-Cache, Tracing, Tests,
> Benchmarks — sowie der Repo-Aufbau und ein Absatz zur Funktionsweise. Die Installation
> steht im [README](../README.md), was Chester an Geodaten *kann*, in
> [`features.md`](./features.md).

## Sub-Agents, Verbose & Slash-Befehle

Im Chat der Oberfläche (und im SelmaKit-Dashboard) gibt es weitere Slash-Befehle (laufen
vor dem LLM): `/qgis` (letzte Karte in QGIS zeigen), `/testprompt <id>` (einen
Benchmark-Prompt im Chat ausführen), `/eval` (Eval-Historie) sowie SelmaKits `/model`,
`/think` u. a. `/verbose` wertet die Oberfläche selbst aus: Ihre Details (Werkzeugaufrufe,
Denken, Kosten) sind von Anfang an an, `/verbose off` blendet sie aus
([`oberflaeche.md`](./oberflaeche.md)); im Dashboard schaltet `/verbose on` sie ein. Sind **Sub-Agents** in der Config aktiviert
(`subagents`-Block), delegiert der Hauptagent in sich abgeschlossene Web-Recherche über
ein `delegate_task`-Tool an isolierte Worker (mitgeliefert: `data-scout` = offene
Geodatenquellen finden, `researcher` = allgemeine Recherche) — das hält den
Hauptkontext schlank. (Sub-Agents bekommen nur Web-/Dateisystem-Werkzeuge, nicht die
Geo-Tools.)

## Den Daten-Cache inspizieren

Chester katalogisiert jeden Datensatz, den er herunterlädt oder erzeugt, in einem
selbst-ablaufenden **GeoCache**. Vom Terminal inspizieren:

```bash
uv run data.py                 # das Inventar (Name, Art, CRS, Ausdehnung, Alter)
uv run data.py --filter ahr    # nach Name/CRS/Art einschränken
uv run data.py --prune         # abgelaufene Datensätze löschen und berichten
```

Im Chat der Oberfläche (und im Dashboard) ist dasselbe als **Slash-Befehle** verfügbar
(laufen vor dem LLM, kein Agent-Turn):

- `/geocache [filter]` — das Inventar; `/geocache prune [--dry-run]`;
  `/geocache rm <dataset>` oder `/geocache rm all [--dry-run]`, um den ganzen Cache
  zu leeren (beide verweigern deine eigenen `source: user`-Daten).
- `/geoconnector` — konfigurierte Connectoren; `/geodataset <connector>` — die
  Ebenen/Tabellen, die ein GeoPackage-/SpatiaLite-/PostGIS-Container bereitstellt.

### Wie lange Daten liegen bleiben

Jeder Datensatz altert ab seiner **letzten Nutzung** aus (nicht ab dem Download), und
`sync` löscht Abgelaufenes. Steuerbar im `geodata`-Block:

```jsonc
"geodata": {
  "ttl_days": 30,                       // Standard-Lebensdauer
  "ttl_by_source": {                    // Ausnahmen je Herkunft
    "connector/*":   7,                 //   alle Downloads: kurz
    "connector/osm": 2,                 //   OSM noch kürzer (exakt schlägt Familie)
    "chester":      90                  //   selbst erzeugte Ergebnisse: lang
  },
  "sync_interval_hours": 6              // 0 = aus
}
```

Die Reihenfolge ist: ein **gepinnter** Wert (`geocache_note` mit `ttl_days`, im Inventar
als `7*` markiert) → der Herkunfts-Sidecar → `ttl_by_source` → `ttl_days`. Nur der Pin
wird gemerkt; alles darunter wird bei jedem Sync neu aus der Konfiguration abgeleitet,
eine Änderung wirkt also sofort auch auf bereits katalogisierte Datensätze. Deine
eigenen Daten unter `geodata.roots` (`source: user`) laufen nie ab.

`sync_interval_hours` betrifft nur den **Gateway**: der Sync läuft ohnehin bei jedem
Start und vor jedem `geocache_list`, was für CLI-Nutzung genügt. Bleibt der Gateway
aber tagelang offen, löst sonst nichts mehr das Ablaufen aus — dann hält ein Intervall
den Cache in Grenzen. Läuft auf einem Daemon-Thread, ohne LLM.

Richte Chester über den `geodata`-Block in `.chester/chester.json` auf deine eigenen
Daten (`geodata.roots` für nur-lesbare, an Ort und Stelle katalogisierte Ordner,
`geodata.postgis` für eine Datenbank) — siehe den `connect-data`-Skill.

## Einen Lauf nachverfolgen (kein OpenTelemetry nötig)

OpenTelemetry ist standardmäßig aus: seit SelmaKit 0.1.26 schaltet es erst ein
`tracing`-Block in `.chester/chester.json` ein (`enabled`, `endpoint`, `project_name`,
`capture_http`), gegen einen beliebigen OTLP/HTTP-Collector. Das übliche Tracing ist
deshalb einfach der Pro-Session-Datensatz, den SelmaKit unter
`.chester/sessions/<key>.json` persistiert. `trace.py` zeigt genau, was der Agent
getan hat — den Prompt, sein Reasoning, jeden Tool-Aufruf mit Argumenten, jedes
Tool-Ergebnis und die finale Antwort:

```bash
uv run trace.py                 # Sessions auflisten (neueste zuerst)
uv run trace.py cli             # vollständiger Trace der Session "cli"
uv run trace.py last            # vollständiger Trace der jüngsten Session
uv run trace.py cli --full      # Tool-I/O nicht kürzen
```

(Das Gateway loggt während des Laufs auch nach stdout; leite es um, wenn du eine
Datei willst.)

## Tests

Chester wird auf vier **Test-Leveln** geprüft — die Systematik steht in
[`test-levels.md`](./test-levels.md). Hier die Bedienung der beiden unteren:

```bash
uv run pytest                  # Test-Level 1: Unit + QGIS-Integration + lokale Geo-Tests
uv run pytest --run-network    # zusätzlich osmnx-/STAC-Netzwerk-Tests
uv run pytest --run-llm        # zusätzlich Ollama-Agenten-Tests (braucht ein laufendes Modell)

uv run probe.py                # Test-Level 2: alle Mikro-Geo-Proben, am Ende k/n
uv run probe.py <id>           # eine Probe, mit Werkzeug-Protokoll
uv run probe.py --list         # Proben mit Operation und Falle auflisten

uv run dialog.py               # Test-Level 4: die Dialoge, Schritte in EINER Sitzung
uv run dialog.py <id>          # einen Dialog, mit vollem Werkzeug-Protokoll
uv run dialog.py --list
```

Test-Level 2 braucht **kein Netz und keinen Judge**: Jede Probe stellt eine Operation
gegen einen exakten Sollwert und prüft am erzeugten Artefakt. Das ist der Vorfilter vor
einem Modellwechsel — Minuten statt eines Bank-Laufs. Die Fixtures liegen in
`probes/fixtures/` (eingecheckt); `probes/make_fixtures.py` erzeugt sie neu und
rechnet dabei jeden Sollwert vor, statt ihn zuzusichern.

QGIS-Tests werden automatisch übersprungen, wenn `qgis_process` nicht gefunden wird.
Sie prüfen geometrische Korrektheit (Pufferfläche ≈ πr², Slope = 45° auf einer
Einheits-Steigung, NDWI-Wasserfläche, die building-heights-Kette), nicht nur, dass
Code läuft. Netzwerk- und LLM-Tests sind bewusst opt-in, damit ein normaler Lauf
ohne Internet und ohne Sprachmodell durchläuft.

## Benchmarks: Wie gut löst ein Modell echte Geo-Aufgaben?

Pytest prüft den Code. Ob ein *Sprachmodell* eine Aufgabe tatsächlich löst, prüft eine
zweite Ebene: eine Sammlung realistischer Szenarien in `agent-test-prompts.jsonl` (die
Rubriken — erwartetes Verhalten, Erfolgskriterien, erwartete Tools — sind in
[`agent-test-prompts.md`](./agent-test-prompts.md) beschrieben).

```bash
uv run testprompt.py                 # alle Test-Prompts auflisten
uv run testprompt.py <id>            # einen Prompt laufen lassen (Rubrik + Live-Antwort)
uv run testprompt.py <id> --judge    # zusätzlich bewerten und archivieren
```

`--judge` bewertet den fertigen Lauf zweifach: ein **LLM-Judge** benotet die Antwort
gegen die Rubrik, und ein deterministischer Check misst aus dem Session-Trace, wie viel
der erwarteten Tools wirklich aufgerufen wurde — und was der Lauf gekostet hat
(Aufrufe, verschiedene Werkzeuge, Umwegfaktor, nicht eingeplante Werkzeuge; bewusst
ohne Schwellenwert, siehe [`agent-test-prompts.md`](./agent-test-prompts.md)). Das Judge-Modell steht in der Config
unter `evals.judge_model` (oder `--judge-model <anbieter/modell>`) — halte es **unabhängig**
vom getesteten Modell; benotet sich ein Modell selbst, warnt der Runner.

Für den ganzen Satz auf einmal:

```bash
uv run evals.py                      # gesamte Sammlung laufen lassen, bewerten, archivieren
uv run evals.py --filter building    # nur passende Tests (hier: die Gebäude-Szenarien)
uv run evals.py --gate               # exit 1 bei jedem FAIL (für CI)
uv run evals.py --report             # nur auswerten, ohne Agent/Judge/Netz
```

Jeder bewertete Lauf hängt eine Zeile an `.chester/evals/history.jsonl` — Regressionsreihe
und Modellvergleich in einem, inklusive Laufzeit (Agent und Judge getrennt gemessen, damit
ein langsamer Judge den Vergleich nicht verzerrt). `--report` aggregiert daraus Bestehensquote,
Tool-Abdeckung und mittlere Aufrufzahl pro Modell; dieselbe Auswertung zeigt der Slash-Befehl
`/eval` im Chat. Ein `-` in einer Spalte heißt „vor Einführung dieser Messung archiviert",
nie „null".

### Messreihen: die Zelle mitschreiben

Wer zwei Aufstellungen gegeneinander misst (`tool-compensation.md`: L+ lokales Modell
mit vollem Chester, F+ gehostetes Modell mit **demselben** Chester, F− dasselbe
gehostete Modell über seine Produktoberfläche ohne Chester), setzt vor dem Lauf, um
welche es sich handelt:

```bash
CHESTER_EVAL_CELL=L+ uv run evals.py            # lokale Basiszelle
CHESTER_EVAL_CELL=F+ uv run evals.py            # dieselbe Bank, gehostetes Modell
```

Das Etikett wird gesetzt, nicht abgeleitet: L+ und L− teilen sich das Modell, F+ den
Werkzeugkasten — der Historie sieht man die Zelle sonst nicht an. **Fehlt es, steht die
Zeile als *unbekannt* in der Historie und nicht in der Basiszelle**; `evals.py` sagt das
vor dem ersten Lauf, damit es nicht erst nach einer Nacht auffällt. Sobald zwei Zellen
Läufe haben, stellt `--report` (und `/eval`) sie je Aufgabe nebeneinander — in Brüchen
(`2/3`), nicht in Prozent — und meldet, wenn die Etiketten sich widersprechen.

Test-Level 4 schreibt nach `.chester/dialogs/history.jsonl` — je Lauf ein Eintrag mit
allen Schritten (Prompt, Werkzeugfolge, Dauer, erzeugte Dateien, Antwort). Über bestanden
entscheiden dort die **maschinellen** Prüfungen; die Auslegungsfragen stehen unbewertet
daneben.

Test-Level 2 hat eine eigene, schlichtere Historie: `.chester/probes/history.jsonl`, eine
Zeile je Probe und Lauf (Zeitpunkt, Modell, bestanden, Dauer, ob der Zeitdeckel gerissen
wurde, und jede einzelne Prüfung). Kein Judge, keine Coverage — die Fragen dieser Stufe
sind mit `assert` zu beantworten. Der Tab **🔬 Test-Level 2** der Bench zeigt sie.

Wer lieber klickt, bekommt dieselbe Maschinerie als Weboberfläche:

```bash
uv run streamlit run test_app.py     # Test-Bench: Ausführen · Bearbeiten/Neu · Historie
```

Die Bench streamt den Tool-Austausch live mit, zeigt die erzeugte Karte eingebettet und
lässt Tests im Browser anlegen und ändern. Sie belegt Port `:8501` — also nicht parallel
zum SelmaKit-Dashboard (`./start.sh --dashboard`) starten; die eigene Oberfläche (`:8800`)
stört sie nicht.

## Chesters Werkzeuge in einem fremden Client (MCP)

Seit 0.1.9 lassen sich Chesters Geo-Werkzeuge auch **ohne Chesters Agenten** benutzen:
als lokaler MCP-Server über stdio, etwa aus Claude Desktop. Derselbe Code, derselbe
Workspace, dieselben Rückgabewerte — nur ohne Chesters Schleife.

```
uv run python -m chester.mcpserver
```

Meldet **83 Werkzeuge** an: dieselben 85, die Chesters Agent ohne QGIS führt, minus
`geo_python_run` und `inspect_map` (beide bleiben draußen), minus `write_plan` und
`read_tool_result` (SelmaKits Rahmenmaschinerie, nicht Chesters Geo-Werkzeuge), plus
`validate_result` und `read_artifact`. Eine Folge davon gehört in jede Auswertung: Chester **kürzt** lange
Werkzeugantworten und reicht ein Handle nach (`read_tool_result`) — über MCP kommt jede
Antwort **ungekürzt** an und kostet den Kontext des Clients. Kein
Modell, kein Anbieter, keine `chester.json` nötig: Wer nur den Server will, braucht die
Einrichtung des Agenten nicht.

**Wohin geschrieben wird, entscheidet der Start — nicht das Modell.** Jede Ausgabe
landet in `<workspace>/geocache/`; ein Dateiname ist alles, was ein Werkzeug entgegen-
nimmt, denn `resolve_path(..., write=True)` reduziert auch einen absoluten Pfad auf
seinen Namen. Der Workspace ist standardmässig der von Chesters Agent (**derselbe
Cache**, absolut aufgelöst, unabhängig davon, mit welchem Arbeitsverzeichnis der Client
den Server startet) und lässt sich je Server mit `CHESTER_WORKSPACE` umlenken — für
eine Messzelle, die ihren eigenen Cache haben soll, ist genau das der Schalter:

```json
"env": { "CHESTER_WORKSPACE": "/pfad/zu/fplusmcp" }
```

**Wie eine Karte beim Client ankommt.** Ein Pfad ist für einen fremden Client keine
Referenz, sondern eine Zeichenkette: Er darf Chesters Cache nicht lesen, und sein
eigener Ausgabepfad liegt in einer VM, in die von aussen nichts zu mounten ist
(gemessen 14.09.2026 — Claude Desktop meldete „Dateien, die an diesem Ort gespeichert
sind, können nicht angezeigt werden" und baute ersatzweise ein Balkendiagramm). Der
Inhalt muss deshalb durch das Protokoll, und dafür gibt es **`read_artifact`**:

- `.png`/`.jpg` → kommt als **Bild** zurück; das Modell sieht es wirklich.
- `.csv`/`.json`/`.geojson`/`.txt` → als Text, jenseits von 100 kB gekürzt **mit Vermerk**.
- `.html` → Absage mit Hinweis auf das PNG daneben (eine Folium-Karte als Text sagt
  nichts über das Bild).
- `.gpkg`/`.tif`/`.laz` → Absage mit Verweis auf `vector_info`/`raster_info`. Das sind
  Daten, keine Ansicht.

Nur Dateien **im Cache dieses Servers** sind lesbar. Das ist kein Detail: Ein Werkzeug,
das Bytes zurückgibt, wäre sonst ein Leseprimitiv für das ganze Dateisystem.

Auf Wunsch hängt der Server das Standbild **automatisch** an jede Rückgabe mit
`picture` — `CHESTER_MCP_ATTACH_PICTURES=1`. Vorgabe ist **aus**, und das ist eine
Messentscheidung: Chesters eigener Agent sieht seine Karte auch nicht von selbst (die
Sichtprüfung des Gates läuft erst ab Strictness-Stufe 2, Vorgabe ist 1). Automatisch
angehängt bekäme die MCP-Zelle einen Blick geschenkt, den die Vergleichszelle nicht
hat. Für den Produktgebrauch anschalten.

**Was der Server mitschreibt.** Jeder Aufruf landet in `<workspace>/mcp-calls.jsonl`
— Zeitpunkt, Werkzeugname, Dauer, `ok`. Nicht die Nutzlast: Argumente können
Base64-Bilder oder ganze Geometrien tragen. Das ist keine Bequemlichkeit, sondern die
einzige Quelle: Claude Desktops eigenes MCP-Protokoll notiert `method="tools/call"`
und lässt die Parameter weg — den Werkzeugnamen **nie**. Von aussen wäre nur die
Anzahl der Aufrufe sichtbar, und Fragen wie „hat das Modell `validate_result`
gerufen?" blieben unbeantwortbar.

Der Client kann **keinen** Workspace anbieten. MCP kennt zwar `roots`, aber SEP-2577
hat server-initiierte Anfragen aus dem Protokoll entfernt; ein Server kann den Client
nicht nach einem Verzeichnis fragen. Das Verzeichnis wird beim Start entschieden oder
gar nicht.

Für Claude Desktop in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "chester": {
      "command": "/pfad/zu/uv",
      "args": ["run", "--directory", "/pfad/zum/repo", "python", "-m", "chester.mcpserver"]
    }
  }
}
```

**Drei Dinge, die dabei anders sind, und sie sind der eigentliche Punkt.**

*Kein Regelblock, nur ein Wegweiser.* Seit dem 04.10.2026 sagt der Server beim Verbinden,
*wofür* er da ist (Geodaten und GIS für DE/CH/AT, amtliche Daten statt Webzahlen) — keine
Methode, kein Zuschnitt, kein CRS. Anlass: Claude Desktop zeigt zurückgestellte
MCP-Server nur mit Namen, und ohne Hinweis beantwortete das Modell eine Geofrage aus der
Websuche, ohne Chester je zu rufen. Was wirkt,
ist nicht, was ein Werkzeug sagt, sondern was es tut und zurückmeldet — und das trägt:
Gemessen am 14.09.2026 über eine echte MCP-Verbindung schnitt `osm_features` bei
„Regensburg" auf die amtliche Grenze (43 Objekte, 5 beschnitten, 0,031 km² außerhalb,
`clipped_to_place: true`), gab dieselbe Abfrage als bloße bbox eine Warnung im
Rückgabewert zurück, und ein 500-m-Puffer auf einer EPSG:4326-Ebene wurde **abgelehnt**
statt abgeraten. Eine Warnung im Rückgabewert ist eine Tatsache über die Welt, kein
Befehl; sie wirkt auch bei einem Modell, das Anweisungen aus Werkzeugtexten ignoriert.

*Keine Fernausführung.* `geo_python_run` und `qgis_python` kommen nicht mit. Preis,
benannt: Was kein Werkzeug abdeckt, ist über MCP nicht erreichbar.

*Keine Erzwingung.* `validate_result` liefert dieselben Befunde wie Chesters Gate —
strukturelle Mängel je Datei, tote Links und Behauptungen über nicht vorhandene Dateien
im Antworttext — mit `must_fix: true/false` als maschinenlesbarem Urteil. Aber nichts
hält einen fremden Client an, es zu rufen. Deshalb steht in jedem Rückgabewert
`enforced: false`: Ein nicht gerufenes Gate soll sich nicht wie ein bestandenes lesen.

## Chester-Team: der Multi-Agent (im Aufbau)

Neben dem Einzelagenten gibt es **Chester-Team**: einen Orchestrator, der die Arbeit
an vier Ressort-Agenten verteilt (Daten, Vektor, Raster, Ausgabe) und
selbst keine Geodaten anfasst. Er läuft **neben** dem Agenten, mit eigenen Ports:

```
uv run ask_team.py "Projiziere … nach EPSG:25832"   # eine Frage, eine Antwort
./start.sh --team                                   # Team-Gateway :8100 + Oberfläche :8800
./start_team.sh                                     # Team-Gateway :8100 + SelmaKit-Dashboard :8601
./test_team.sh                                      # Test-Bench gegen das Team, :8602
```

Die Ports stehen im Block `team` der `.chester/chester.json` (`webchat_port`,
`dashboard_port`, `bench_port`; fehlt der Block, gelten die Vorgaben). Dort stehen auch
das Modell der Ressorts (`ressort_model`, Vorgabe: das Hauptmodell) und ihre Deckel
(`ressort_request_limit`, `ressort_timeout_s`). Das Team startet nie Telegram — zwei
Bots können sich kein Token teilen. Jeder Ressort-Aufruf landet als Zeile in
`.chester/workspace/team-runs/ressort-calls.jsonl`; jede Mess-Historie trägt seit dem
19.09.2026 das Feld `agent` (`agent` oder `team`), damit sich die beiden Varianten nie
vermischen. Wer die Bench-Skripte direkt aufruft, wählt das Team mit
`CHESTER_AGENT=team`.

## QGIS an- oder abschalten

QGIS ist seit 0.1.7 eine **Option**. Der Rechenkern — Zuschnitt, Verschneidung,
Puffer, Rasterstatistik, Hangneigung, Erreichbarkeit im Netz — liegt in GeoPandas,
rasterio und networkx und kommt mit `uv sync` mit. Wer QGIS installiert hat, bekommt
zusätzlich `qgis_search`/`qgis_run` über rund 760 Algorithmen, den PyQGIS-Notausgang
`qgis_python` und die Live-Steuerung des QGIS-Desktops.

In `.chester/chester.json`:

```json
"geodata": { "use_qgis": false }
```

Damit bleiben die drei QGIS-Fähigkeiten **ganz** draußen — auch auf einer Maschine, auf
der QGIS installiert ist. Nachgezählt am 28.11.2026: **26 Fähigkeiten und 85 Werkzeuge
ohne QGIS**. (Ältere Angaben in dieser Datei nannten 20/65 und 19/85 — beide waren
falsch und widersprachen einander; die Zahl stammt jetzt aus einem Lauf über
`geo_capabilities()`, nicht aus einer Schätzung.) Der Notausgang `geo_python_run`
bleibt in beiden Fällen da.

Für einen einzelnen Lauf, ohne die Konfiguration umzuschreiben:

```
CHESTER_NO_QGIS=1 uv run ask.py "…"     # aus
CHESTER_NO_QGIS=0 uv run ask.py "…"     # an, übersteuert die Konfiguration
```

Nicht betroffen ist **GRASS**: eigene Installation, eigene Suche. `fill_sinks` und
`flow_accumulation` laufen auch im QGIS-losen Modus, alles andere an Terrain (Neigung,
Exposition, Schummerung, Rauheit) braucht ohnehin nichts davon.

## Aufbau

```
setup.py                Gerüst — .chester/-Config + Workspace-Identität + Skills
agent_build.py          Capability-Factory (default_capabilities + geo) + Konstanten
gateway.py              Backend — selmakit.Gateway + Geo-Capabilities, SSE auf :8000
dashboard.py            Streamlit-Web-UI (selmakit.dashboard.run, spricht mit Gateway)
ask.py                  schlanker CLI-Chat (einmalig / interaktiv)
trace.py                Session-Trace-Viewer (Prompt → Tools → Antwort)
data.py                 GeoCache-Inventar ansehen/aufräumen (ohne LLM)
testprompt.py           einen Benchmark-Prompt ausführen + benoten (Test-Level 3)
evals.py                die ganze Prompt-Sammlung ausführen + Auswertung
probe.py                Mikro-Geo-Proben fahren (Test-Level 2, ohne Judge/Netz)
dialog.py               mehrstufige Dialoge fahren (Test-Level 4, eine Sitzung)
test_app.py             Test-Bench als Weboberfläche (Bank, Historie, Proben, Dialoge)
install.sh              geführte Erstinstallation (uv, Pakete, Config, QGIS, LLM)
start.sh                Gateway + eigene Oberfläche starten (--dashboard: SelmaKit-Dashboard)
chester/
  qgis_env.py           qgis_process finden + Headless-Env (PROJ/GDAL)
  qgis_process.py       QgisProcess: list/help/run-Wrapper + Algorithmus-Cache
  workspace.py          resolve_path: unsaubere Pfade auf den Workspace kollabieren
  gate.py               erzwingende Validierungs-Schranke (Struktur/Visuell/Redundanz)
  geofacts.py           gemeinsame Fakten-Leser über Vektor/Raster (ohne Subprozess)
  probes.py             Prüfarten + Historie der Test-Level-2-Proben (ohne Modell)
  dialogs.py            Prüfarten + Historie der Test-Level-4-Dialoge (ohne Modell)
  osmclip.py            OSM-Download auf die angefragte Grenze schneiden + berichten
  plausibility.py       Plausibilitätsbänder je Größenordnung (Höhe, Fläche, Neigung …)
  geocache.py           GeoCache: Inventar, Ablauf, Disk-Abgleich, Hintergrund-Sync
  geoconfig.py          Leser für den geodata-Konfigblock (Agent + CLI teilen ihn)
  provenance.py         Herkunfts-Sidecars (<datei>.meta.json: Quelle, Lizenz, TTL)
  evalhistory.py        Auswertung der Benchmark-Historie (für --report und /eval)
  evalcells.py          Zellen-Etikett der Messreihe (CHESTER_EVAL_CELL) + Zwei-Zellen-Ansicht
  *tools.py             die Hüllenschicht: hier stehen die Werkzeuge (Docstring =
                        Werkzeugbeschreibung), die Capability ist nur der Adapter
  qgis_bridge.py        LiveBridge: In-QGIS-Socket-Server (QtNetwork) für Live-Steuerung
  qgis_startup.py       `QGIS --code`-Einstieg, der die Bridge startet
  qgis_live_client.py   Chester-seitiger Socket-Client + Reuse/Launch (ensure_running)
  lod2.py · dgm1.py · boundaries.py · citymodel.py   offene DE-Datenquellen-Connectoren
  swisstopo.py · austria.py                          CH-/AT-Connectoren (DACH-Erweiterung)
  gtfs.py                                            ÖPNV-GTFS-Connector (DACH)
  regions.py                                         Land-/CRS-bewusste Quellenwahl (region_profile)
  capabilities/         die Geo-Domänen-Tools (SelmaKit-Capabilities):
    qgis · discovery · perception · vector · validation · mapoutput ·
    inventory · connectors · lod2 · boundaries · citymodel · statistics ·
    transit · qgis_live · qgis_python
skills/                 SKILL.md-Workflow-Rezepte
samples/                reproduzierbare Beispieldaten-Generatoren
doc/                    Docs: features, usage, qgis-process, qgis-bridge, geodata-concept, geodata-search, validation-concept, visual-validation, test-levels, agent-test-prompts
.chester/              Laufzeitzustand: Config, Sessions, Workspace, Memory (gitignored)
```

## Wie es funktioniert (in einem Absatz)

Eine natürlichsprachige Anfrage tritt in die SelmaKit-Agent-Schleife ein (wahrnehmen →
planen → handeln → **validieren** → ausgeben). Das LLM ruft Tools: Es kann einen Ort
`geocode`n, mit `stac_search` nach Szenen suchen, mit `fetch_raster` ein Band holen,
mit `fetch_dem`/`fetch_dgm1` Terrain (30 m bzw. 1 m), mit `fetch_lod2`/`fetch_cityjson`
gemessene Gebäudehöhen bzw. 3D-Modelle, mit `stats_table`/`fetch_boundaries` amtliche
Statistik + passende Grenz-Geometrie, mit `geodata_search` einen Open-Data-Katalog nach
einer Ebene, die OSM fehlt, jeden QGIS-Algorithmus suchen/beschreiben/ausführen, mit
`detect_water` via NDWI, Vektoren filtern, `check_crs` / `sanity_check_result`,
`render_map` (inklusive einer wertklassifizierten Choroplethe), `render_buildings_3d`
(3D-HTML) und `qgis_show` / `qgis_show_3d`, um das Ergebnis live in einem
QGIS-Desktop-Fenster (2D oder 3D) zu öffnen. QGIS läuft headless als Subprozess für die
Verarbeitung (nie PyQGIS
in-process), sodass die Umgebung des Agenten sauber bleibt. Korrektheit — CRS, Fläche,
Plausibilität — ist ein Pflichtschritt, weil Geodaten-Ergebnisse objektiv richtig oder
falsch sind.

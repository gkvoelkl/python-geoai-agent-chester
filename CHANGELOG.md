# Changelog

Alle nennenswerten Änderungen an Chester. Format nach
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionierung nach
[Semantic Versioning](https://semver.org/lang/de/).

Chester ist ein **Forschungsvehikel**, kein Produkt — „experimentell" ist kein
Übergangszustand. Schnittstellen dürfen sich zwischen Vorabversionen ändern.

## [Unreleased]

## [0.3.0] — 2026-12-05

Ein Minor-Schritt für **Chesters eigene Oberfläche** (Paket `chester-ui`): `./start.sh`
öffnet sie statt des SelmaKit-Dashboards. Sie zeigt, was im Cache liegt und wie es
entstanden ist — Daten, Prompts, Karten, ihre Beziehungen als Graph, Gebäude als
LoD2-Schalen in 3D —, mit dem Chat in der Mitte. Dazu mehrere Fehler, die lange Läufe
abbrechen ließen (Websuche ohne Treffer, überlaufendes Kontextfenster, überlastetes
Overpass), und ein Laufprotokoll, das auch einen gescheiterten Lauf nachvollziehbar macht.

### Neu

- **Oberfläche: Daten herunterladen.** Jeder Datensatz der linken Spalte lässt sich als Datei
  holen (⤓ in der Zeile, „Herunterladen" in den Details); ein Shapefile kommt als ZIP mit allen
  Teilen. Dazu: Schrift etwas größer, und ein bloßes `/verbose` zeigt nur noch den Zustand,
  statt die Details auszuschalten.
- **`fetch_lod2` liefert die Gebäudefunktion** als Spalte `function`: den ALKIS-Code aus
  `bldg:function`, z. B. `31001_1000` für Wohngebäude. Bisher wurde er beim Lesen der
  Kacheln verworfen.
- **Eigene Oberfläche** (Paket `chester-ui`, Svelte 5 + FastAPI): `./start.sh` startet
  sie statt des SelmaKit-Dashboards (das gibt es weiter mit `--dashboard`). Sie zeigt die
  Daten im Cache auf einer Karte und als Tabelle, getrennt nach **Input** (aus Connectoren)
  und **Output** (von Prompts berechnet), die Karten, die mehrere Daten bündeln, die
  bisherigen Prompts mit ihren Antworten, den **Zusammenhang** als Graph und daneben das
  Programm von Chester-Code (rechts, als Reiter Karte | Tabelle | Zusammenhang); in der
  Mitte ein Chat mit Agent, Team oder Code, mit dem laufenden
  Plan, einem Knopf zum **Abbrechen** und einem Dialog für die **Einstellungen**. Raster
  erscheinen als Kacheln mit Schummerung und dem Wert unter dem Mauszeiger; Karten werden
  so eingefärbt, wie Chester sie gezeichnet hat. Beschreibung:
  [`doc/oberflaeche.md`](./doc/oberflaeche.md). Wer Chester nur benutzt, braucht dafür kein
  Node — das Frontend liegt gebaut im Repository. Ein Reiter **3D** neigt die Karte und
  zeigt die LoD2-Gebäude aus dem Cache als echte Schalen mit Dachform (three.js); was kein
  Stadtmodell hat, wird aus seiner Höhenspalte (`measured_height`, `height`) hochgezogen; `/verbose` im
  Chat zeigt zu jedem Lauf Werkzeugargumente und -ergebnisse, das Denken und die Kosten;
  im Zusammenhang lassen sich die Rechtecke mit der Maus verschieben.
- **Relationen zwischen Prompt, Daten und Karte** (`chester/relations.py`): Jeder Lauf hält
  fest, welche Daten er geholt, gelesen und berechnet hat, welche Karte welche Daten bündelt
  und wie sie eingefärbt ist, dazu Antwort und — bei Chester-Code — die Programme. Das liegt
  im Cache und verschwindet mit ihm.
- **Laufende Läufe abbrechen** (`CancelCapability`): auch mitten in einem Modellaufruf. Bei
  Chester-Team greift der Abbruch erst am nächsten Schritt des Orchestrators.

### Behoben

- **`osm_features` weicht auf einen zweiten Overpass-Server aus**, wenn der erste überlastet
  ist (429/502/503/504). Sind alle belegt, sagt das Werkzeug dem Modell, es in diesem Lauf
  nicht erneut zu versuchen — vorher wiederholte es sofort und wartete jedes Mal bis zu drei
  Minuten. Findet Overpass nichts, kommt ein Hinweis auf die Schreibweise der Tags.
- **Ein gescheiterter Lauf hinterlässt Frage und Abbruchgrund** im Laufprotokoll
  (`.chester/logs/runs/`, `uv run trace.py`). Bisher gingen beide verloren, weil die
  Sitzung nur nach einem erfolgreichen Lauf gespeichert wird.
- **Ein langer Lauf endete mit einem Fehler, nachdem er ausgelagerte Webseiten durchsucht
  hatte.** Große Werkzeugergebnisse wurden als eine einzige Zeile gespeichert; eine Suche darin
  brachte die ganze Seite zurück (bis 50 000 Zeichen) und füllte das Kontextfenster des lokalen
  Modells. Jetzt wird zeilenweise gespeichert und ein Lesezugriff auf 12 000 Zeichen begrenzt
  (`chester/runtime/spill.py`).
- **Eine Websuche ohne Treffer beendete den ganzen Lauf.** Der DuckDuckGo-Client wirft bei null
  Treffern eine Ausnahme, und statt einer Antwort stand nur `No results found.` im Chat
  (gemessen mit einer Frage zum ALKIS-Gebäudefeld). Fehler von `duckduckgo_search` und
  `web_fetch` kommen jetzt als `ok: false` beim Modell an; es antwortet dann aus eigenem
  Wissen und sagt das (`WebAccessCapability`).
- **Startskripte hielten einen offenen Browser-Tab für einen belegten Port** — sie prüfen
  jetzt nur lauschende Sockets. `start.sh` prüfte außerdem noch Ollama, obwohl Chester über
  llama.cpp läuft; jetzt fragt es `/models` am konfigurierten Modellserver.

- **Der Agent nahm in Bayern Copernicus (30 m) statt DGM1 (1 m)** — der Docstring von
  `fetch_dem` empfahl sich selbst als Standard für Gelände, `fetch_dgm1` warb nur für
  „fine terrain“. Jetzt ist DGM1 in Bayern, NRW, Brandenburg und Mecklenburg-Vorpommern
  ausdrücklich *die* Höhenquelle, auch für einzelne Punkthöhen; `fetch_dem` gilt nur
  außerhalb. Der Bank-Prompt `bayerwald-heights-dgm1` besteht seither (Arbersee 935 m,
  Arber 1453 m).

### Geändert

- **Bayern: Lizenz von LoD2 und DGM1 ist CC BY 4.0**, wie das Open-Data-Portal der
  Vermessungsverwaltung sie heute nennt — vorher stand DL-DE→BY 2.0 in der Herkunftsdatei.
  Bereits zwischengespeicherte Daten tragen den alten Text, bis sie neu geholt werden.
- **`osm_features`: `place=` ist der erste Weg für benannte Gebiete** — vorher kostete der
  Umweg über die Bounding Box in jedem OSM-Lauf eine Runde.
- **`zonal_stats` gibt die Werte je Zone zurück** (`values`: Zone, Wert, Abdeckung;
  höchstens 50, die Zone heißt wie in den Daten) — nicht nur den Pfad der Datei. Ein
  Chester-Code-Lauf hing zuvor eine Viertelstunde daran, die Mittelwerte je Stadtbezirk
  aus der Datei zu lesen.

## [0.2.0] — 2026-11-08

Ein Minor-Schritt, weil sich seit 0.1.8 die Gestalt geändert hat: Chester ist ein
uv-Workspace aus sechs Paketen, QGIS ist optional (ein eigener Kern rechnet ohne), und
neben dem Agenten stehen drei weitere Zugänge — Chester-MCP für fremde Clients,
Chester-Team als Multi-Agent und Chester-Code. Lokal läuft Chester auch hinter
llama.cpp (`local/…`).

Diese Ausgabe ist nicht vollständig: Zwischen 0.1.8 und hier liegen rund 65 Commits
(eigener Kern ohne QGIS, Chester-MCP, die Paketaufteilung, Chester-Team, SelmaKit-
Updates), die hier nicht einzeln nachgetragen sind — ihre Spur sind die
Commit-Nachrichten und die [Code-Map](./doc/code-map.md). Unten steht, was seit Ende
Oktober dazukam.

### Neu

- **Chester-Code** (`packages/chester-code`, [`doc/chester-code.md`](./doc/chester-code.md)):
  ein sechstes Paket, ein Agent, dessen einziges Werkzeug `run_code` ist — jede Aufgabe
  wird ein Python-Programm über Chesters Werkzeuge. Vor dem Code ein Anforderungsschritt
  (Gebiet, Ebenen, CRS, Methode), dazu Quellen-Handbücher mit Vorlagenprogrammen.
  Einstieg `uv run ask_code.py "…"`, Bench mit `CHESTER_AGENT=code`.
- **Typisierte Rückgaben** (`chester/toolreturns.py`): 19 Werkzeuge sagen jetzt, was sie
  zurückgeben — `features` ist eine Zahl, die Ausgabe von `osm_features` liegt in
  EPSG:4326. Chester-Code zeigt das dem Modell im Programm-Stub.
- **Statische Programmprüfung** für Chester-Code: Ein Programm, das Grad-Koordinaten
  puffert, nach dem Aufteilen nur die Punkte behält, einen benannten Ort nicht zuschneidet
  oder eine Reisezeit als Kreis rechnet, läuft nicht, sondern kommt mit Zeile und Abhilfe
  zurück. Im Vergleich mit Nemotron 3.5: ohne Prüfung 25 Schulen gepuffert, mit 84.
- **Mechanische Bank-Prüfungen**: 16 Prompts der Benchmark-Bank tragen `checks` —
  Werkzeug aufgerufen oder nicht, CRS und Anzahl des Ergebnisses, ein Messwert in der
  Antwort. `testprompt.py` wertet sie nach jedem Lauf aus, vor dem Judge;
  `uv run benchcheck.py <id>`, `--compare` legt sie neben die Judge-Urteile.
- **Fehlerklassen** in `evals.py --report`: warum Läufe scheitern (fehlende Operation,
  Schleife, Parameterfehler, …).
- Bank-Prompt `bayerwald-heights-dgm1` und Dialog `regensburg-streets-filter-then-sum`,
  beide aus echter Nutzung.

### Behoben

- **`inspect_map` brach jeden Lauf ab**, wenn das Hauptmodell über llama.cpp ohne
  Bildverarbeitung lief (HTTP 500 „image input is not supported“, keine Sitzung). Das
  Bild geht jetzt an `model.vision_model`.
- **Eine Choroplethe über eine Spalte mit nur einem Wert** wurde fast weiß gezeichnet —
  eine Isochrone verschwand so von der Karte. Solche Ebenen bekommen eine feste Farbe;
  `render_map` verweigerte die Karte in diesem Fall außerdem fälschlich mit „column not
  found“.
- Ein Modell, das für einen ausgelassenen Parameter die Zeichenkette `"None"` schickt,
  bekommt ein echtes `None`.
- `check_crs` meldet ein geografisches CRS über `safe_for_measurement`, nicht mehr über
  `ok: false` — ein Programm hielt das für einen Werkzeugfehler.
- Das Gelände-Handbuch von Chester-Code riet für ganze Städte zum 30-m-Modell, weil es
  DGM1 auf „a few km²“ begrenzt sah; es sind rund 200 km².

## [0.1.8] — 2026-09-14

Ein Umbau ohne neues Verhalten: Chesters Werkzeuge stehen jetzt **einmal** da und
werden von einem Adapter angeboten statt in ihm zu wohnen. Anlass ist
Chester-MCP — Chesters Geo-Werkzeuge für einen fremden Client —, aber der Gewinn ist
schon vorher da: Die Fähigkeiten sind wieder lesbar, und die Regel „ein Kern ohne
Rahmen" gilt für die Werkzeuge mit.

### Geändert

- **Die Werkzeughüllen sind aus den Fähigkeiten herausgewandert.** Neunzehn reine
  Module `chester/*tools.py` tragen Werkzeuge, Helfer und Instruktionsblock; die
  Fähigkeit ist nur noch der Adapter, der sie für pydantic-ai einhängt — typisch 42
  bis 54 Zeilen. Kein `pydantic_ai`, kein `selmakit` in der neuen Schicht, und weil
  `tests/test_structure.py` genau `chester/*.py` prüft, ist das eine **geprüfte**
  Eigenschaft und keine Absichtserklärung. Der Docstring einer Hülle *ist* die
  Werkzeugbeschreibung; beide Adapter lesen denselben Text.
- **`capabilities/discovery.py`: 2141 → 302 Zeilen.** Die einundzwanzig
  Beschaffungswerkzeuge liegen jetzt in acht Modulen nach Thema — `geocodetools`,
  `osmtools`, `demtools`, `ogctools`, `filetools`, `stactools`, `catalogtools`,
  `pointcloudtools` —, dazu `discoveryshared` für Helfer, die quer liegen. Beim
  Schneiden hat die 400-Zeilen-Grenze einen besseren Schnitt erzwungen, als geplant
  war: `fetch_vector` ist kein OGC-Dienst und steht jetzt allein, weil bei einem
  Dienst erst zu fragen ist, was er anbietet, und bei einer Datei nicht.
- **`vectorops.py` ist von `chester/capabilities/` nach `chester/` gezogen.** Das
  Modul war immer rahmenneutral, lag aber unterhalb der Werkzeugschicht und fiel
  deshalb aus der Reinheitsprüfung, die nur `chester/*.py` ansieht.
- **Die Lint-Ausnahme ist mitgewandert, nicht dupliziert.** `C901`/`PLR0915` gilt für
  `chester/*tools.py` genauso wenig wie für die Fähigkeiten — dort messen die Zahlen
  die Anzahl der Werkzeuge, nicht verworrenen Code.

Unverändert bleibt, was der Agent sieht: Werkzeugnamen, Signaturen, Rückgabewerte und
Instruktionen sind dieselben. Nachgezählt statt angenommen — nach jedem Schnitt wurde
geprüft, welche Werkzeuge die Fähigkeit registriert.

**Noch nicht umgestellt** und im Protokoll begründet: `connectors`, `statistics` und
`inventory` tragen Klassen*methoden* statt nur Feldern; `mapoutput` bräuchte zuerst
eine Aufteilung seiner 634 Zeilen Render-Interna. Die QGIS-Fähigkeiten bleiben, wo sie
sind — sie gehören nicht zu Chester-MCP.

## [0.1.7] — 2026-09-13

Der rote Faden dieser Ausgabe ist die **Messung selbst**: Chester wird gegen ein
gehostetes Frontier-Modell gestellt, und der Apparat dafür musste erst einmal die
Wahrheit sagen. Zwei der drei Befunde unten sind keine Geo-Fehler, sondern Fehler
daran, *wie gemessen wird* — ein Lauf, der an einer Voreinstellung stirbt, und eine
Ausgabe, die aus dem Arbeitsbereich entkommt und dabei das Validierungs-Gate blind
macht.

### Neu

- **Ein gehosteter Lauf stirbt nicht mehr mitten im Denken.** `max_tokens` deckelt
  Denken **und** Antwort zusammen, und SelmaKits `ModelConfig` kennt das Feld nicht —
  also griff pydantic-ais Provider-Vorgabe von **4096**. Auf dem Ollama-Pfad fiel das
  nie auf, weil dort gar kein Deckel gesetzt wird. **Gemessen 2026-09-13** an
  `heldout-regensburg-danube-bridges` mit `claude-sonnet-5`: Nach 18 Werkzeugaufrufen
  brach der Lauf ab, **bevor ein Zeichen Antwort entstand** — Werkzeugabdeckung 0,75,
  die Kette war auf dem richtigen Weg, das Urteil lautete 0/5. Die neue
  `ModelLimitsCapability` setzt `model.max_tokens` (Vorgabe 32000, nicht das
  Maximum: Ein Lauf, der bis zum Budgetende denkt, ist schlechter als einer, der
  antwortet), und wie beim Prompt-Cache **nur im Anthropic-Zweig** — eine Einstellung,
  die in den lokalen Pfad sickerte, veränderte die Vergleichszelle. Nachgewiesen an
  einem Lauf über 300 deutsche Zahlwörter, der vorher gestorben wäre.
- **Eine Ausgabe bleibt im GeoCache, auch wenn das Modell einen absoluten Pfad
  nennt.** `resolve_path` reichte absolute Pfade durch — richtig fürs **Lesen** von
  Quelldaten, falsch fürs **Schreiben**. Gemessen am selben Lauf: `render_map` bekam
  `/tmp/donau_bruecken_regensburg_v2.html` und schrieb dorthin, ohne Inventareintrag,
  ohne Touch-on-Read-Schutz, ohne TTL, in ein Verzeichnis, das macOS wegräumt.
  **Der Zweitschaden war der teurere:** Das Gate prüft Datensätze, die der Lauf
  erzeugt *und* die Antwort erwähnt — die Antwort nannte einen Pfad ausserhalb des
  Caches, also fand es die geschnittenen Ebenen nicht und meldete fälschlich
  „extent unresolved", obwohl `vector_clip` zweimal gegen die amtliche Stadtgrenze
  gelaufen war. Ein Defekt hat den zweiten ausgelöst. `resolve_path(..., write=True)`
  schaltet beide Lese-Durchlässe ab; 45 schreibende Aufrufstellen tragen es, die
  lesenden bleiben unberührt. Ein absolutes Ziel wird auf seinen Dateinamen reduziert,
  eine **bestehende** absolute Datei nicht am Ort überschrieben — das wären Quelldaten.

- **Ein benoteter Lauf weiß jetzt, zu welcher Messzelle er gehört.** Die
  Kompensationsreihe vergleicht L+ (lokales Modell, voller Chester), F+ (gehostetes
  Modell, *derselbe* Chester) und später L− (lokal, ohne Führung) — und keine zwei
  davon sind an dem unterscheidbar, was die Historie bisher mitschrieb: L+ und L−
  teilen sich das Modell, F+ den Werkzeugkasten. `CHESTER_EVAL_CELL` setzt das
  Etikett, `chester/evalcells.py` schreibt es zusammen mit `use_qgis` in jede Zeile.
  **Fehlt es, heißt das *unbekannt*, nie „L+"** — eine still unter die Basiszelle
  sortierte Nacht verfälschte genau die Zahl, um die es geht. Der Preis ist eine
  unzuordenbare Nacht, wenn die Variable vergessen wird; deshalb sagt `evals.py` es
  vor dem ersten Lauf und nicht im Bericht. Gegenprobe eingebaut statt behauptet:
  `--report` meldet eine Zelle mit zwei Modellen, ein Modell in zwei Zellen (außer
  L+/L−), ein `use_qgis`, das sich mitten in der Reihe umlegt, und unetikettierte
  Läufe neben etikettierten — die Lehre aus den fünf verbrannten Rückhalte-Tests:
  eine Regel ohne Feld hält nicht.
- **`--report` und `/eval` stellen zwei Zellen je Aufgabe nebeneinander** —
  `2/3` gegen `1/3`, dazu Coverage und Aufrufe je Schritt. In **Brüchen, nicht in
  Prozent**: bei drei Wiederholungen ist „2/3" das Gemessene, „67 %" eine
  Genauigkeit, die die Daten nicht tragen. Solange nur eine Zelle Läufe hat, bleibt
  die Tabelle weg, denn eine einzelne Spalte liest sich wie ein Ergebnis.

- **Ein vertippter Ebenenname kostet einen Aufruf, nicht den Lauf.** Alle elf
  Vektoroperationen liessen `gpd.read_file` durchwerfen: die `DataSourceError`
  verliess das Werkzeug und beendete die Sitzung. Gemessen 2026-09-07
  (`supermarket-accessibility-choropleth`): Das Modell schrieb
  `regress_supermarkets_split_polygon.gpkg` statt `regensburg_…` und der Lauf war
  nach 930 s tot. Jetzt kommt eine Absage zurück, samt `did_you_mean` aus dem, was
  wirklich im Arbeitsbereich liegt — beim gemessenen Fall genau der richtige Name.
- **Der Prompt nennt kein Werkzeug mehr, das es nicht gibt.** Bei abgeschaltetem
  QGIS standen **29** Verweise auf `qgis_clip`, `qgis_reproject`, `qgis_show`,
  `qgis_run("native:joinattributestable")` & Co. im System-Prompt — auf Werkzeuge
  also, die der Agent nicht hatte. Gemessen 2026-09-07
  (`swiss-terrain-slope-grindelwald`): Er rief kein einziges davon auf (er konnte
  nicht), schrieb aber „Since I can use qgis_process or just run it via GDAL in
  python" und verlor 16 Minuten, bevor er das vorhandene `slope` fand. Wo es eine
  geprüfte Entsprechung gibt, steht sie jetzt dort (`vector_clip`,
  `vector_reproject`, `vector_field_sum`, `service_area`, `vector_join`); die reinen
  Desktop-Sätze (`qgis_show`, `qgis_show_3d`, `qgis_show_wms`,
  `qgis_show_pointcloud`) erscheinen nur noch, wenn QGIS da ist.
  `tests/test_instructions_match_toolbox.py` hält es fest: 0 Nennungen ohne
  Werkzeug in **beiden** Betriebsarten.
- **`vector_join`** — die einundzwanzigste geprüfte Operation und die letzte Lücke im
  QGIS-freien Betrieb: der Statistik-Join. Er meldet `joined`/`unjoined` und benennt
  die Ursache, wenn die Schlüssel sich nur in führenden Nullen unterscheiden — die
  Falle aus der Probe `join-leading-zero-ags`, wo `native:joinattributestable`
  `JOINED_COUNT: 0` lieferte und die Ausgabedatei vollständig aussah, mit einer in
  jeder Zeile leeren Spalte.
- **Eine Rasterkarte zoomt jetzt auf ihre Daten.** Bei einem Raster als Basisebene
  setzte `render_map` nur den Mittelpunkt und liess `zoom_start` weg — folium nahm
  seine Vorgabe 10, also rund 50 km Blickfeld. Gemessen 2026-09-07
  (`swiss-terrain-slope-grindelwald`): Das Hangneigungsraster deckte 1,1 x 0,8 km ab
  und war ein paar Pixel gross; die Karte war leer. Die Judges lasen die Rueckgabe,
  fanden die Rechnung richtig und gaben „passt". Jetzt zoomt die Karte auf die
  Vereinigung der Rastergrenzen. Vektorkarten waren nie betroffen — `gdf.explore()`
  zoomt selbst —, weshalb der Fehler nur im reinen Rasterfall ueberlebt hat.
- **Ein toter Link in der Antwort ist jetzt ein Befund.** Das Gate hatte für
  „Karte da, aber nicht erreichbar" schon eine Stufe; sie hing an `_mentioned` und
  ging deshalb an dem Fall vorbei, der am 2026-09-07 in `dop-aerial-regensburg`
  auftrat: Die Antwort endete mit `[Luftbild](_the_absolute_path_from_the_tool_call_)`
  — das Modell hatte die *Beschreibung* des Pfades in die Klammer geschrieben, denn
  die Instruktion nannte ihn nur in Prosa. Über 75 Bank-Läufe viermal, in drei
  Wortlauten. Neu ist `_dead_link_targets`: ein Markdown-Link, dessen Ziel keine
  Datei ist, löst die Stufe aus und wird im Retry wörtlich zitiert. Weblinks ohne
  Schema (`www.example.org`) und nie erwähnte Zwischenansichten bleiben unberührt.
  Die Instruktion zeigt jetzt eine Form zum Abschreiben statt einer Beschreibung zum
  Paraphrasieren.
- **Die Bench zeigt die Karte auch dann, wenn sie zu groß zum Einbetten ist.** Eine
  12-MB-HTML um ein Luftbild wurde mit „Too large to embed" abgetan, obwohl
  `render_map` daneben ein 677-KB-PNG geschrieben hatte — genau für diesen Fall.
  `show_map` bettet ein, solange es geht, und zeigt sonst das Standbild. Die drei
  Ansichts-Helfer sind dabei nach `benchview.py` gewandert (`test_app.py` 1101 statt
  1157 Zeilen).
- **`vector_merge`** — die zwanzigste geprüfte Operation, aus einem Lauf entstanden.
  Am 2026-09-07 teilte der Agent in `buffer-schools-500m` eine gemischte Schul-Ebene,
  projizierte die drei Teile einzeln um — und musste sie dann mit rohem `pd.concat`
  zusammenlegen, weil es dafür nichts Geprüftes gab. Genau diese eine Datei kam ohne
  Provenienz-Sidecar heraus, während die anderen zehn des Laufs einen hatten.
  `vector_merge` gleicht die CRS an und meldet, welche Ebene bewegt wurde, welche
  Spalten nur in einem Teil vorkamen und ob dabei wieder eine gemischte Ebene
  entstanden ist. **Nachgemessen statt behauptet:** `pd.concat` etikettiert zwei
  bekannte, verschiedene CRS *nicht* still um — es bricht ab. Still ist der andere
  Fall: eine Ebene **ohne** CRS übernimmt das Etikett der Nachbarin und behält ihre
  Koordinaten, mit einer Warnung, die im Subprozess von `geo_python_run` niemanden
  erreicht. Diesen Fall lehnt `vector_merge` ab.
- **Die 20 Kernoperationen sind Werkzeuge, nicht nur Namensraum-Funktionen.** Neun
  Vektoroperationen als `vector_*` auf der bestehenden `VectorCapability`, dazu die
  neue `GeoCoreCapability` mit den elf für Raster, Terrain und Netzwerk
  (`rasterize`, `sample_raster`, `zonal_stats`, `raster_calc`, `slope`, `aspect`,
  `hillshade`, `ruggedness`, `fill_sinks`, `flow_accumulation`, `service_area`).
  Alle bleiben zusätzlich im Namensraum von `geo_python_run` gebunden, für den Fall,
  dass mehrere Schritte in einem Schnipsel billiger sind als mehrere Aufrufe.
  **Warum, gemessen** (`buffer-schools-500m`, QGIS aus): Der Agent rief das
  *Werkzeug* `vector_split_by_geometry` ungefragt auf und rührte dieselben
  Operationen im Namensraum kein einziges Mal an — in seinen Schnipseln stand
  „Since I can't call 'reproject' inside here", und er verbrauchte sogar einen
  Aufruf darauf, die Verfügbarkeit zu prüfen. Zehn Aufrufe, durchgehend
  `outputs: []` und `calls: []`, kein einziger Provenienz-Sidecar. Was im
  Werkzeugkatalog steht, wird benutzt; was nur in der Prosa steht, nicht — die
  Instruktion behauptete die Bindung, und das Modell glaubte sie nicht.
- **Eine Regel für den lesenden Web-Zugriff.** Die Werkzeuge `duckduckgo_search` und
  `web_fetch` bringt SelmaKit seit jeher mit — eine Messung am 2026-09-06 hatte das
  Gegenteil behauptet und nur `geo_capabilities()` angesehen statt des kombinierten
  Fähigkeitssatzes. Neu ist deshalb nicht der Zugriff, sondern die **Grenze**:
  Dokumentation, Lizenzen und Endpunkte ja, Geodaten und Zahlen nein — was von einer
  Webseite kommt, hat kein CRS, keinen Provenienz-Sidecar und nichts, wogegen die
  Validierung prüfen könnte. Abgerufene Seiten gelten ausdrücklich als **nicht
  vertrauenswürdige Eingabe**: zu lesen, nicht zu befolgen.
- **QGIS ist eine Option, keine Voraussetzung.** Fehlt es, bleiben die drei
  QGIS-Fähigkeiten ganz draußen statt als Werkzeuge, die beim ersten Aufruf werfen —
  23 Fähigkeiten / 89 Werkzeuge mit QGIS, 20 / 65 ohne. Der Rechenkern (GeoPandas,
  rasterio, networkx) kommt mit `uv sync` mit und ist über `geo_python_run`
  erreichbar; wer QGIS installiert, bekommt zusätzlich den Katalog aus rund 760
  Algorithmen, den PyQGIS-Notausgang und die Desktop-Brücke. Geschaltet wird über
  `geodata.use_qgis` in `.chester/chester.json` (Vorgabe `true`), für einen
  einzelnen Lauf über `CHESTER_NO_QGIS=1`/`=0`. README und `doc/usage.md`
  entsprechend umgestellt (Phase KQ Schritt 4).
- **Erreichbarkeit im Netz ohne QGIS** (`chester/networkops.py`): `service_area` auf
  networkx, mit derselben Geschwindigkeitstabelle wie der QGIS-Weg. Die Rückgabe
  stellt die Isochronenfläche neben einen Luftlinienkreis gleicher Reichweite — am
  Regensburger Dom 56 % —, damit sichtbar wird, ob das Netz überhaupt Umwege
  erzwungen hat. Ein Startpunkt über 1 km vom Netz wird abgelehnt, und ein nicht
  genodetes Netz wird als Ursache benannt statt als leeres Ergebnis (Phase KQ 3c).
- **Terrain und Hydrologie ohne QGIS** (`chester/terrainops.py`): `slope`, `aspect`,
  `hillshade`, `ruggedness` in reinem numpy — gegen eine analytisch bekannte
  30°-Ebene auf 1e-5° genau, ohne jede neue Abhängigkeit; `fill_sinks` und
  `flow_accumulation` über GRASS als Subprozess (0,49 s für Projekt, Import und
  `r.watershed`). GRASS bleibt **optional**: fehlt es, laufen die vier
  numpy-Operationen weiter und die zwei anderen sagen, was fehlt (Phase KQ 3b).
- **Die vier Rasteroperationen auf rasterio** (`chester/rasterops.py`): `rasterize`,
  `sample_raster`, `zonal_stats`, `raster_calc` — ohne QGIS und ohne neue
  Abhängigkeit (`rasterstats` geprüft und verworfen). nodata wandert in keine
  Statistik ein, jede Zone meldet ihre `coverage`, und eine Zone, die das Raster
  nicht erreicht, bekommt `null` statt 0 (Phase KQ Schritt 3).
- **Ein Guard vor dem GeoPandas-Notausgang.** Ein Schnipsel, der eine geprüfte
  Funktion nachbaut, wird einmal abgewiesen und bekommt sie genannt — samt dem, was
  sie zusätzlich liefert (Provenienz, `calls`, die Absage bei Grad-CRS). Anlass ist
  gemessen: Im ersten QGIS-losen Lauf fand der Agent `geo_python_run` sofort und
  schrieb darin dreimal rohes geopandas; das Ergebnis war richtig, aber `outputs`
  und `calls` blieben leer und keine der drei erzeugten Dateien trug einen
  Provenienz-Sidecar. Einrundig und nach jedem ausgeführten Schnipsel wieder scharf.
- **Die neun Vektoroperationen auf GeoPandas** (`chester/geoops.py`): `reproject`,
  `buffer`, `clip`, `intersection`, `extract_by_location`, `extract_by_attribute`,
  `dissolve`, `add_field`, `field_sum` — ohne QGIS lauffähig, mit den Fallen kodiert,
  die dieses Projekt bezahlt hat (Puffer in Grad wird abgelehnt, leeres Ergebnis wird
  ausgesprochen, Auswählen bleibt von Schneiden unterschieden). Sie liegen **neben**
  dem rohen Stack im Namensraum von `geo_python_run`: Das Modell ruft die geprüfte
  Funktion, wenn sie passt, und rechnet von Hand, wenn nicht — im selben Schnipsel.
  Am selben Datensatz gemessen: QGIS' Clip lieferte 18 Objekte, dieser 80, mit beiden
  Geometriearten erhalten (Phase KQ Schritt 2).
- **`geo_python_run` — ein GeoPandas-Notausgang ohne QGIS.** Ein Schnipsel läuft im
  Subprozess von Chesters eigenem Interpreter, mit `gpd`/`pd`/`np`, `shapely`,
  `pyproj` und `rasterio` im Namensraum. Zwei geprüfte Helfer sind mit dabei:
  `read_vector` sammelt die Pfadschreibweisen ein und meldet eine gemischte Ebene,
  bevor darauf gerechnet wird, `write_vector` legt die Ausgabe im GeoCache ab, stempelt
  die Provenienz und macht die Ausgabenliste exakt statt geraten. Beide tragen ihre
  Aufrufe als `calls` in den **Inhalt** der Rückgabe — dort, wo ein Validator sie sieht;
  in Metadaten wäre ein Unterprozess unsichtbar, was am selben Tag an CodeMode
  gefunden wurde. Erster Schritt zu QGIS-als-Option (Phase KQ).
- **Große Werkzeugrückgaben werden ausgelagert statt abgeschnitten.**
  `tool_output_limits` aus `pydantic-ai-harness`: über 10.000 Zeichen wandert die volle
  Rückgabe in einen Speicher unter `.chester/workspace/overflow`, das Modell bekommt
  1.000 Zeichen Vorschau plus einen Handle und liest mit `read_tool_result` gezielt
  nach — mit `offset`, `limit`, `pattern`. Gilt für **alle** Werkzeuge.
  Der in 0.1.6 von Hand gebaute Deckel in `qgis_python` ist dafür entfallen: Er schnitt
  bei 4.000 Zeichen verlustbehaftet ab und hätte die Auslagerung, für die er gedacht
  war, gerade verhindert — von zwei Deckeln gewinnt der kleinere.

## [0.1.6] — 2026-09-06

Ein roter Faden, wieder derselbe wie in 0.1.5, eine Etage tiefer: **ein Werkzeug, das
`ok: true` meldet, hat damit noch nichts getan.** Sechs stille Erfolge, alle an einem
Tag aus Läufen herausgemessen, alle geschlossen — und die Ursache hinter zweien davon
war nicht Chester, sondern QGIS.

### Behoben

- **Ein Join, der nichts trifft, ist kein Erfolg.** `native:joinattributestable` gab
  `JOINED_COUNT: 0, UNJOINABLE_COUNT: 4` zurück, `qgis_run` reichte das als `ok: true`
  weiter; die Ausgabedatei trug alle Gemeindepolygone und in jeder Zeile eine leere
  Spalte. Ursache war der AGS als `int64` gegen den AGS als Text mit führender Null —
  Bayern hat den Länderschlüssel 09, es trifft also jeden bayerischen Schlüssel.
  `_did_nothing_warning` sagt es jetzt, mit dem Weg zur Angleichung.
- **Voll rein, leer raus.** `native:clip` machte aus 127 Polygonen 0, danach zählte
  `countpointsinpolygon` in die leere Ebene und `intersection` schnitt sie erneut —
  drei Erfolgsmeldungen über nichts. `_empty_result_warning` vergleicht Ein- und
  Ausgabe und braucht dafür kein Wissen über den Algorithmus.
- **Ein GeoPackage-Kopf, der lügt.** Die Ursache der beiden vorigen: QGIS' Processing
  schreibt beim Durchreichen einer gemischten Ebene einen Kopf mit nur *einem* Typ —
  aus dem korrekt als `GEOMETRY` deklarierten Bestand wurde `POINT`, bei unverändertem
  Inhalt. Jeder Folgeschritt glaubt dem Kopf und liefert still nichts. Nachgestellt in
  sechs Zeilen; über GDAL direkt tritt es nicht auf. `_type_declaration_warning` nennt
  es beim Namen; die Werkzeuge, die eine solche Ebene herunterladen, melden sie
  schon beim Erzeugen (siehe unten).
- **Ein `print` darf das Kontextfenster nicht aufbrauchen.** `print(geom.asWkt())`
  einer Landkreisgrenze sind 451.593 Zeichen; zwei davon beendeten einen
  29-Minuten-Lauf am Kontextlimit. `qgis_python` deckelt Rückgabe und Ausgabe.
- **Der PyQGIS-Guard prüft erst seine Zuständigkeit.** `os.listdir` und eine
  CSV-Kopfzeile zu lesen ist keine Geoverarbeitung; drei von fünf Abweisungen eines
  Laufs gingen daran verloren. Und ein Nulltreffer der Ersatzsuche gibt den Schnipsel
  nicht mehr frei — die Suchwörter stammen aus den Bezeichnern des Schnipsels, nicht
  aus der Aufgabe.
- **Das Gate meldete eine Datei als fehlend, die es gab.** `_absent_claims` merkte
  sich den Basisnamen und beurteilte nur dessen erste Schreibweise; eine im selben
  Absatz korrigierte Angabe wurde übersprungen. Eine Datei fehlt jetzt erst, wenn
  **keine** Nennung auf sie zeigt.

### Neu

- `vector_split_by_geometry` — eine Ebene mit mehreren Geometrietypen wird zu einer
  Datei je Typ, **und sonst ändert sich nichts**: Jedes Objekt behält seinen exakten
  Typ, seine Attribute und das CRS. Rechnet bewusst in Python; ein Split über QGIS
  erbte genau den Defekt, gegen den er gebaut ist.
- `osm_features` (und die beiden anderen Werkzeuge, die eine Vektorebene
  herunterladen) melden `mixed_geometry` samt Folge und Ausweg, **bevor** gerechnet
  wird; `vector_info` ebenso. Der Ort ist gemessen, nicht geraten: Der Lauf, der den
  Befund lieferte, rief `vector_info` kein einziges Mal auf — gewusst hat der Agent
  von der Mischung aus `geometry_types` in der `osm_features`-Rückgabe, also dort, wo
  die Ebene entsteht.
- Zweiter Retry-Topf im Gate für den einen Mangel, dessen Behebung keinen
  Werkzeugaufruf kostet (wirkungslos, bis SelmaKit das Budget durchreicht —
  `gkvoelkl/python-selmakit` Issue #1).
- Test-Level 4: `tool_touched` vergleicht Straßennamen normalisiert, statt an einer
  Schreibweise zu scheitern.

### Geändert

- **Vollständigkeit des Repositoriums.** 17 Quell- und Testdateien lagen seit dem
  01.09. unversioniert im Arbeitsverzeichnis, darunter zwei, die `chester/capabilities/__init__.py`
  importiert. Ein frischer Klon hätte nicht gestartet — nicht in einem Test, sondern
  beim Import. Genau die Fehlerklasse „läuft nur auf meiner Maschine", die
  `internal/technical-debt.md` als strukturell unsichtbar führt; sie war es, bis eine
  Vollständigkeitsprüfung vor dieser Veröffentlichung sie sichtbar machte.
- Abhängigkeiten: `ruff` 0.16.5 → 0.16.6, `streamlit` 1.62.0 → 1.63.0 (`blinker`
  entfällt damit). Die Modellbibliotheken (`pydantic-ai`, `logfire`, `pyproj`) bleiben
  bewusst stehen: Ein Sprung dort wäre drei Tage vor einem Messfenster von Chesters
  eigenen Änderungen nicht mehr zu trennen.

## [0.1.5] — 2026-08-30

Ein roter Faden, an fünf Stellen dasselbe: **was ein Werkzeug nicht sagt, erfindet das
Modell.** Ein Lauf meldete „26 % des Stadtgrüns liegen an einer Straße" — richtig sind
96 %, und der Unterschied war ein einziges Waldpolygon, das zu 97 % außerhalb der Stadt
liegt und ungeschnitten mitkam. Dieselbe Aufrufkette, dieselbe Prosa, dieselbe Note.
Der Zuschnitt wanderte daraufhin in den Rückgabewert des Werkzeugs, und derselbe Agent
antwortete beim Kontrollversuch **94,5 %** statt 20 % — ohne eine neue Instruktion.

Daneben entsteht eine neue Prüfstufe: **Test-Level 2**, Mikro-Geo-Proben mit einer
Operation, einem exakten Sollwert und ohne Judge. Sie fand im ersten Lauf, wofür sie
gebaut wurde: eine falsche UTM-Zone (25833 statt 25832), die in einer Bank-Aufgabe
unsichtbar geblieben wäre, weil Fläche und Karte plausibel aussehen.

Die Version fasst auch **0.1.4** mit ein (getaggt am 26.08., ohne eigenen Eintrag).

### Hinzugefügt

- **Test-Level 2 — Mikro-Geo-Proben** (`probe.py`, `chester/probes.py`,
  `agent-probe-tasks.jsonl`, Fixtures in `samples/probe/`): zehn Aufgaben, jede mit
  **einer Falle**, gemessen am erzeugten Artefakt und an den Rückgabewerten der
  Werkzeuge — nie am Antworttext. Kein Judge, kein Netz. Skelett aus PostGIS-Referenz
  und OGC Simple Features, Inhalt aus den belegten Fehlerklassen (Grad statt Meter,
  Berührung statt Schnitt, Summe statt Vereinigung, AGS mit führender Null …).
  Erster Messstand mit `gemma4:26b-mlx`: **6/10 in 22 Minuten**. Systematik der vier
  Stufen in [`doc/test-levels.md`](./doc/test-levels.md).
- **Ein Tab in der Bench** für Test-Level 2: Proben ansehen, bearbeiten (mit
  Validierung der Prüfarten), einzeln oder alle fahren, Ergebnisse aus
  `.chester/probes/history.jsonl` lesen.
- **Abdeckung im Rückgabewert** — `fetch_dem`/`fetch_dgm1`/`fetch_dop` melden
  `covers_request` (getrennt nach Ausdehnung und nodata), `qgis_zonal_stats` markiert
  Zonen, die ein Raster nur teilweise füllt. Ohne das ist ein Mittelwert über 40 %
  eines Bezirks eine Zahl wie jede andere.
- **`qgis_zonal_stats` gibt die Zahlen zurück**, nicht nur den Pfad: Zonenzahl,
  min/max/mittel und die Extreme **mit Namen**. Anlass: ein Lauf rechnete achtzehn
  Bezirksmittel korrekt und nannte keines davon.
- **`qgis_reproject` nennt das Zielsystem beim Namen** (`target_crs_name`) — vorher
  riet die Antwort und nannte EPSG:25832 „Gauß-Krüger".
- **`render_map` sagt, was es gezeichnet hat** (`styling`: Farbe und Punktzahl je
  Ebene) und warnt, dass `cmap`/`scheme`/`k` ohne `column` wirkungslos sind. Das
  Sehmodell bekommt dieselbe Legende in den Prüf-Prompt.
- **[`doc/einordnung.md`](./doc/einordnung.md)** — Chester auf der Autonomiestufen-
  Leiter von Li, Ning et al. (2025, *Annals of GIS*): ein **data-aware System (Stufe 3)
  mit einem Fuß in Stufe 4** auf der `local scale`, jede Behauptung mit Beleg aus dem
  Repository und den Grenzen daneben.

### Geändert

- **`osm_features(place=…)` schneidet jetzt wirklich auf die Grenze zu**
  (`chester/osmclip.py`) und meldet die Kosten (`features_trimmed`, `features_split`,
  `area_outside_km2`). Vorher versprach die Werkzeugbeschreibung den Zuschnitt und
  osmnx lieferte alles, was die Grenze *berührt*. `clip=false` behält das alte
  Verhalten. **Verhaltensänderung**: Flächen und Zählungen über ein benanntes Gebiet
  fallen kleiner und richtiger aus.
- **`ask()` gibt die validierte Antwort zurück** — mit der Anmerkung des
  Validierungs-Gates, die in den gespeicherten Nachrichten nicht steht. Beide Runner
  schreiben sie als `[gate] …`-Zeile ins Protokoll und benoten diese Fassung.
  *Der Weg dahin gehört zur Änderung:* Am 27.08. so gebaut und nur auf Unit-Ebene
  geprüft; am 30.08. im ersten Dialoglauf widerlegt — SelmaKit 0.1.32 fing das
  Ergebnis-Ereignis in `run_stream_events` ab, `ask()` lieferte immer `None`, und jede
  Gate-Meldung blieb für Protokoll, Trace und Judge unsichtbar. Stromaufwärts behoben
  in **SelmaKit 0.1.33**; Chester verlangt diese Version jetzt und weist den Weg mit
  einem echten Lauf nach (`test_ask_returns_the_validated_answer`).
- **Die Bank steht bei 33 Aufgaben** (vorher 36): `dop-ndvi-no-nir-bayern`,
  `total-building-footprint-area` und `building-height-gini` sind nach Test-Level 2
  umgezogen. Der lange geführte Fixture/Live-Mismatch ist damit erledigt — die beiden
  Tests waren nie falsch gerechnet, nur falsch einsortiert.
- **`tools_expected` kodiert keine Route mehr**, wo Chesters Eskalationslehre einen
  besseren Weg vorsieht (`osm_features|wfs_features`, `fetch_dem|fetch_dgm1`).
- **Dokumentation zusammengeführt**: `data-escalation.md` ist als §7 in
  [`geodata-search.md`](./doc/geodata-search.md) aufgegangen, `urban-data-concept.md`
  entfällt (der gültige Rest steht in [`features.md`](./doc/features.md)).

### Behoben

- **Die Sichtprüfung beurteilte die falsche Sache** — zweimal an einem Tag: einmal
  hielt das Sehmodell eine blau gefüllte Stadtgrenze für die Vegetationsfläche, einmal
  erfand es Münchner Ortsnamen auf einer Regensburger Karte, während die Frage nach
  einem Puffer ging, der gar nicht gezeichnet war. Der Prüf-Prompt nennt jetzt die
  Ebenen mit ihren Farben und verbietet Ortsnamen, die nicht im Bild stehen. **Nicht**
  die Modellgröße war schuld: dasselbe 8B-Modell urteilt seither richtig, während ein
  30B-Modell nach 25 Minuten keine Antwort hatte (45 GB belegt, halb auf der CPU —
  vor der Parameterzahl das Kontextfenster prüfen).
- **Der Proben-Runner** hatte drei Fehler, die erst der erste echte Lauf zeigte: kein
  Zeitdeckel (eine Probe kreiste **elf Stunden** über 82 Werkzeugaufrufe), gepuffertes
  `stdout` (ein Hintergrundlauf sah zehn Minuten lang wie ein Hänger aus) und die kalte
  Prefill innerhalb der Messung (gemessen worden wäre der Cache). Alle drei behoben;
  eine Probe darf mit `timeout_s` einen eigenen Deckel mitbringen.
- **`keep_geom_type` greift bei gemischten Ebenen nicht** — geopandas ignoriert es mit
  einer stillen Warnung, und eine OSM-Grenzabfrage liefert genau das. Der Zuschnitt
  hält die Geometriefamilien jetzt selbst fest.
- **Zeilen zu subtrahieren zählt falsch**: Ein zerschnittenes Multipolygon kommt als
  mehrere Zeilen zurück (314 rein, 324 raus) — der Bericht zählte daraufhin `-10`
  verlorene Objekte. Jetzt zählt der Index, nicht `len()`.

### Abhängigkeiten

- **`selmakit >= 0.1.34`** (vorher 0.1.27). Die Anhebung ist inhaltlich nötig, nicht
  kosmetisch: Ab **0.1.33** reicht `run_stream_events` das Ergebnis-Ereignis weiter —
  erst damit erreicht die Gate-Notiz Protokoll, Trace und Judge. **0.1.34** trennt den
  gewollten Abbruch (Zeitdeckel der Prüfstufen) vom verlorenen Stream im Protokoll und
  macht den Leser der Sitzungsdateien öffentlich (`selmakit.session`).
  Der Preis der Anhebung steht in `internal/`: 0.1.33 entfernte die Transcript-Ansicht,
  an der `benchlive.py` hängt — die Bench-Laufansicht wird nicht nachgebaut, sondern
  auf das eigene Protokoll gestellt.

### Bekannte Grenzen

- **Der Judge begründet mitunter erfunden.** Zweimal an zwei Tagen traf er die
  richtige Note und stützte sie auf eine Tatsache, die nicht stimmt („Regensburg liegt
  bei 150–250 m" — es sind 326–470 m). Solange nur die Note zählt, ist das harmlos;
  sobald Begründungen zitiert werden, nicht mehr.
- **Zwei Proben scheitern reproduzierbar** am lokalen Modell: der AGS-Join mit
  führender Null und der Gini über drei Werte — beide auch mit geschärfter Aufgabe und
  größerem Zeitdeckel.

## [0.1.3] — 2026-08-20

Ein Wartungslauf mit einem roten Faden: **einem Lauf beim Arbeiten zusehen können.**
Die Bench zeigt jetzt eine getaktete Zeitleiste statt zweier Halbbilder, jeder Lauf
hinterlässt ein Protokoll, und die drei Stellen, an denen ein Lauf bisher spurlos
verschwinden konnte, sind geschlossen.

Beim Hinsehen kam der zweite Faden von selbst: **stille Fehler laut machen.** Vier
Defekte hatten sich hinter einem `ok: true` versteckt — ein `native:clip`, das 138
von 247 Supermärkten wegwarf, weil sie als Polygon statt als Punkt kartiert waren;
eine flache Ebene, die als 3D-Ansicht gemeldet wurde; ein PostGIS-Abruf mit `bbox`,
der still nichts lieferte; `POINTS`/`POLYGONS`, die als Pfad nicht aufgelöst wurden
und als „Datei fehlt" erschienen. Jeder davon meldet sich jetzt selbst, jeder ist
mit einem Test festgenagelt.

Dazu zieht das Entwicklungs-Harness nach — die Typprüfung deckt das **ganze** Repo
statt nur `chester/` (42 verborgene Befunde, alle behoben), `--update-baseline`
verweigert das Entschärfen, und eine PostGIS-Testdatenbank mit echten ATKIS-Daten
hat den Connector zum ersten Mal Ende zu Ende bewiesen. Zuletzt bekommt die Frage,
die hinter dem Projekt steht, einen Versuchsplan: *wie viel kann ein Werkzeugkasten
für ein kleines lokales Modell ausgleichen?*
([`doc/tool-compensation.md`](./doc/tool-compensation.md)).

### Hinzugefügt

- **Die Laufansicht der Bench** (`benchlive.py`) — **eine** Zeitleiste statt zweier
  Halbbilder (Textprotokoll live, aber ohne Struktur · SelmaKit-Transkript
  strukturiert, aber erst nach dem Turn). Tool-Aufruf und sein Ergebnis stehen in
  *einer* Zeile, ungekürzt hinter dem Aufklapper, jede Zeile mit Uhrzeit und Abstand
  zur vorigen; eine Tool-Zeile bekommt beim Ergebnis ihre Laufzeit. Auch für
  **vergangene** Läufe. Wiederholte Instruktionsblöcke werden zu einer Zeile gefaltet,
  die nennt, welcher Abschnitt sich geändert hat — im gemessenen Lauf wurden 212
  Zeilen so zu 80.
- **„Welcher Test ist dran?"** — neben dem 🎲-Knopf schlägt 🕐 in der Bench den Test
  vor, der **noch nie** gelaufen ist, und wenn es den nicht gibt, den am längsten
  ungenutzten; in der Auswahlliste steht das Alter je Test, damit auch die Wahl von
  Hand informiert ist. „Benutzt" wird aus **drei** Quellen zusammengesetzt, weil keine
  für sich vollständig ist: die Protokolle gibt es erst seit dieser Version, die
  Historie kennt nur benotete Läufe, und die Session-Datei löscht `--fresh` zu Beginn
  des Laufs, zu dem sie gehört. An der echten Bank gemessen: 36 Tests, 5 nie gelaufen,
  ältester echter Lauf am 17.07. — einen Monat vor dem frühesten Protokoll. Die
  Protokolle allein hätten 30+ Tests für unbenutzt erklärt.
- **Ein Protokoll je Lauf** unter `.chester/evals/runs/` — das zeitgestempelte
  Protokoll plus eine Kopie des Session-Traces, verlinkt aus der Historie. Die Kopie
  ist der Punkt: SelmaKit schreibt den Trace je Session-*Schlüssel*, der nächste Lauf
  desselben Tests überschreibt ihn. Ohne Kopie lebte die Aufzeichnung eines Laufs
  genau bis zum nächsten.
- **`GeoSkillGuideCapability`** — die Auswahlregel für Skills, die pydantic-ai 0.1.26
  fallen ließ. Dessen Hinweis „die Werkzeuge einer Capability bleiben verborgen, bis
  sie geladen ist" stimmt allgemein und ist für Chester falsch: seine Skills tragen
  *keine* Werkzeuge. Ein Modell, dem man sagt, ihm fehlten Werkzeuge, die ihm nicht
  fehlen, hat keinen Grund zu laden. Gemessen vorher: **zwei** `load_capability`-Aufrufe
  über 65 Sessions, beide namentlich verlangt — kein Skill hat sich je selbst gewählt.
- **„Welches Feature meine ich?"** — `vector_info(path, values_of="name")` listet die
  Werte einer Spalte in der Reihenfolge der Ebene (`geofacts.column_values`, ohne
  Geometrien gelesen, also auch auf 40.000 OSM-Objekten billig). Dieselbe Frage wurde
  in einem Benchmark-Lauf fünfmal als PyQGIS-Schleife geschrieben, weil kein Werkzeug
  sie beantwortete. Fehlt die Spalte, kommt die Liste der vorhandenen zurück — eine
  fehlende Spalte ist eine Frage, keine Ausnahme.
- **Gate-Stufe V1b: hält die Ebene die Fläche, die sie zu halten behauptet?**
  (`gate._area_identity_problems`) Eine Ebene mit *einem* Objekt, dessen `name` kein
  Wort mit dem Dateinamen teilt, löst einen Retry aus. Anlass: ein Lauf zählte
  Haltestellen in `innenstadt_boundary.gpkg`, das die UNESCO-Relation „Altstadt von
  Regensburg mit Stadtamhof" enthielt — strukturell makellos, inhaltlich eine andere
  Frage. Referenzfrei, verglichen werden die zwei Aussagen der Datei über sich selbst.
  Gemessen an 10 echten Ebenen: 2 Befunde, beides derselbe defekte Umriss, keine
  Fehlalarme.
- **`chester/visioncaps.py`** — die Frage, ob ein Modell überhaupt ein Bild
  entgegennehmen kann, *bevor* eines angehängt wird (siehe „Behoben").
- **`qgis_run_python` führt statt nur auszuführen**: der Namensraum enthält jetzt jede
  `Qgs*`-Klasse wie die QGIS-Python-Konsole, und ein `NameError`/`ImportError` bringt
  einen `hint` mit den passenden Werkzeugen zurück. Die belegte Gefahr ist, dass der
  Notausgang zum ersten Griff wird: in einem Lauf 15 von 24 Aufrufen, davon 5 an
  halluzinierten APIs gescheitert, wo benannte Werkzeuge je einen Aufruf gebraucht
  hätten.
- **Ein Strukturtest über die Capability-Menge** — ein `Gateway.from_config` ohne
  `capabilities=` stellt stillschweigend SelmaKits Standardsatz wieder her und gäbe
  einem Aufrufer einen *anderen* Agenten als dem Rest.

- **Eine PostGIS-Testdatenbank mit echten Fachdaten** — ATKIS® Basis-DLM für Stadt
  und Landkreis Regensburg (92 Tabellen, 198.808 Objekte, EPSG:25832) in einem
  lokalen Container, dazu eine QGIS-Projektdatei in der **amtlichen**
  Symbolisierung (Bayern liefert sie mit; die Styles sind übernommen, nicht
  erfunden). Damit lief der PostGIS-Connector zum ersten Mal Ende zu Ende — und
  legte sofort die beiden Fehler frei, die unter „Behoben" stehen. Der Aufbau ist
  ausdrücklich ein **Testgerüst, kein zweiter Installationsweg**, liegt außerhalb
  der Veröffentlichung (`postgis_test_db/`, wie `internal/`) und fehlt Chester
  nicht: ohne ihn meldet der Connector schlicht nichts.

- **[`doc/tool-compensation.md`](./doc/tool-compensation.md)** — „Wie wichtig sind
  ausgereifte Tools für lokale Standard-Modelle?": der Versuchsplan zu der Frage,
  die hinter Chester steht — **nicht** „Modell oder Werkzeuge?", sondern *wie viel
  kann ein Werkzeugkasten für ein kleines lokales Modell ausgleichen?* Aufbau:
  dieselben Aufgaben, dasselbe Modell, vier Ausbaustufen des Werkzeugkastens (roher
  QGIS-Zugriff → Instruktionen → geprüfte Abkürzungen und Warnungen im Rückgabewert
  → erzwungene Validierung). Ausdrücklich ein **Plan, kein Ergebnis**: Der
  Stufenschalter ist nicht gebaut, gemessen ist nichts. Kurzfassung in
  [`doc/agent-test-prompts.md`](./doc/agent-test-prompts.md) §0, Leitfrage neu im
  README.

### Geändert

- **SelmaKit 0.1.27** (von 0.1.26).
- **Die Typ-Ratsche prüft jetzt das ganze Repo**, nicht nur `chester/`. In der Lücke
  zwischen `mypy chester` und dem repo-weiten `ruff check .` hatten sich 42 Befunde
  angesammelt, ohne dass `./check.sh` je rot wurde — 38 davon in `test_app.py`, und
  33 von denen aus *einer* Ursache: das Ergebnis-Dict der Bench verliert seinen Typ
  auf dem Weg durch `st.session_state`. Zwei `TypedDict` stellen ihn wieder her.
  Alle 42 behoben, 105 Dateien sind typsauber gestellt.
- **`--update-baseline` verweigert das Entschärfen.** Der Guard über die
  typsauberen Module sagte bisher nur *„beheben, nicht die Baseline nachziehen"* —
  und wurde von genau diesem Befehl überschrieben, inklusive stiller Streichung der
  Datei aus der Liste. Jetzt bricht der Schreibvorgang ab und nennt Datei und
  Ausweg; eine Datei zu entschärfen verlangt eine Änderung von Hand, die im Diff
  sichtbar bleibt.
- **`psycopg2-binary` ist jetzt eine erklärte Abhängigkeit, `psycopg` (v3) dafür
  entfallen.** Der PostGIS-Connector hat sich bis dahin in `geoconnectors_list`
  angeboten und beim ersten Zugriff mit `ModuleNotFoundError` abgebrochen — der
  Grund steckt im DSN: Für `postgresql://…`, die Form in
  [`doc/geodata-concept.md`](./doc/geodata-concept.md) und in der Testdatenbank,
  wählt SQLAlchemy **psycopg2**; psycopg 3 käme nur bei `postgresql+psycopg://` zum
  Zug. Es war damit installiert, aber von keiner Zeile benutzt.
- **`CronCapability` wird aus SelmaKits Standardsatz gefiltert** — über den dafür
  vorgesehenen `capabilities=`-Haken, kein Fork. Kein Geo-Lauf hat je einen Job
  geplant, und Chesters eigene Aufräumläufe liegen auf einem Daemon-Thread. Gemessen:
  **211 Token**, 0,7 % des Prompts — wer hier mehr erwartet, prüfe erst, wo die Token
  wirklich liegen (63 % sind Werkzeugschemata).
- **Die Instruktionen sagen jetzt, wo die amtlichen Grenzen aufhören.** Das BKG endet
  bei der Gemeinde; ein *Stadtbezirk* oder *Ortsteil* liegt darunter und ist schlicht
  nicht im Datensatz. Der Weg dorthin führt über `geodata_search` und das Portal der
  Stadt — und **nie** über ein ähnlich klingendes OSM-Polygon: auf „Innenstadt"
  antwortet OSM mit dem Welterbe-Umriss, auf „Zentrum" mit einem Punkt.
- **Eurostat wird über httpx geholt, nicht über `urllib`.** urllib prüft TLS gegen den
  Systemspeicher, der auf dieser Maschine keinen Aussteller für `ec.europa.eu` führt —
  jeder Eurostat-Aufruf starb an `CERTIFICATE_VERIFY_FAILED`, während Wikidata und
  Weltbank durchgingen. Die Quelle sah dadurch selektiv kaputt aus statt falsch
  konfiguriert. httpx bringt certifi mit.
- Schreibweise durchgehend **„Geo-AI"** statt „GeoAI".

### Behoben

- **Der Fallback für ein blindes Hauptmodell war unerreichbar — für genau die Modelle,
  für die er gebaut wurde.** `inspect_map` hängte seinen Schnappschuss ans Hauptmodell
  und verließ sich darauf, dass ein Textmodell das *sagt* und mit
  `via_vision_model=True` nachfragt. Ollama lehnt aber die **Anfrage** mit HTTP 400 ab,
  bevor das Modell ein Token liest; die Exception reißt den Event-Stream ab, und weil
  SelmaKit eine Session nur bei vollständigem Ergebnis schreibt, bleibt vom Lauf
  **nichts** übrig. Gemessen an `walk-isochrone-hauptbahnhof`: 634 s korrekte
  Geoverarbeitung, danach keine Spur und nichts zu bewerten. Die Entscheidung fällt
  jetzt vor dem Anhängen des Bildes. Die Erkennung ist bewusst zaghaft — „sieht nichts"
  nur bei ausdrücklicher Auskunft, sonst bleibt alles wie bisher: falsch in diese
  Richtung kostet einen unnötigen Sprung zum Fallback-Modell, falsch in die andere den
  Lauf. Hintergrund in [`doc/visual-validation.md`](./doc/visual-validation.md) §7.
- **Eine flache Ebene wurde als 3D-Ansicht gemeldet.** `qgis_show_3d` gab jeder
  Polygonebene ein 3D-Symbol und meldete Erfolg — bei einer Ebene mit Z zu Recht, bei
  einer flachen lagen die Grundrisse platt auf dem Boden in einem 3D-Fenster. Der
  Extrusionszweig war tot: `extrusion_height` wurde von **keinem** Aufrufer je gesetzt,
  und gesetzt wäre es eine Konstante für die ganze Ebene gewesen statt der Höhe je
  Gebäude. Jetzt wird eine flache Ebene **je Objekt** aus ihrer Höhenspalte extrudiert
  (Positivliste, angeführt von `measured_height`; `height_field` überschreibt sie) —
  und eine Ebene ohne jede Höhe kommt unter `flat` **mit Warnung** zurück statt als
  Erfolg. Bewusst keine „erste numerische Spalte": ein Gebäude nach seiner Fläche oder
  seiner OSM-ID zu extrudieren sähe aus wie eine 3D-Stadt und wäre Unsinn.
- **Ein QGIS-Algorithmus durfte still einen Geometrietyp wegwerfen.** `native:clip`
  und Verwandte schreiben **einen** Typ; bei gemischtem Eingang behalten sie den
  ersten und verlieren den Rest wortlos. Gemessen an
  `supermarket-accessibility-choropleth`: 247 OSM-Supermärkte hinein (109 Punkte,
  138 Polygone), 107 heraus — und weil OSM die *größeren* Märkte als Gebäudefläche
  erfasst, überlebten die kleinen. Die fertige Choroplethe meldete 18 Supermärkte
  für einen Landkreis, der 80 hat; jeder Aufruf sagte `ok: true`. Der `_run`-Punkt,
  der schon die Provenienz stempelt, vergleicht jetzt die **tatsächlichen**
  Geometrietypen von Ein- und Ausgabe und benennt, was verschwand. Gelesen statt
  gefragt: der GeoPackage-Kopf nennt genau einen Typ und behauptete hier `Point`.
- **`POINTS`/`POLYGONS` wurden nicht als Pfade aufgelöst.** `qgis_run` mit
  `native:countpointsinpolygon` scheiterte deshalb an „Could not load source layer
  for POLYGONS: … not found" — ein Pfadfehler in den Worten einer fehlenden Datei.
  Im selben Lauf kostete das vier Schritte Dateisuche.
- **Ein bbox-Abruf aus PostGIS lieferte still nichts.** `geodataset_fetch(bbox=…)`
  nimmt WGS84 wie jede bbox in Chester, verglich die Hülle aber ohne Umprojektion
  mit der Geometrie der Tabelle. Bei allem außer EPSG:4326 fragte das, ob ein
  Rechteck um x=12, y=49 **Meter** Daten bei x=727000, y=5434000 berührt — und
  PostGIS beschwert sich nicht, es antwortet nein. Gemeldet wurde
  `selection matched 0 features`: eine falsche Antwort im Kostüm einer leeren, und
  von beiden die schwerer zu bemerkende, weil „da ist nichts" bei einer räumlichen
  Abfrage plausibel klingt. Gefunden beim allerersten Lauf des Connectors gegen
  echte Daten (0 statt 48 Objekten).
- **PyQGIS sah die Hälfte seiner Provider nicht.** Auf macOS leitet QGIS sowohl das
  Provider- als auch das Paketdaten-Verzeichnis aus dem Prefix mit einem `Contents`
  zu viel ab. Folge: nur 17 der 34 Provider — **kein `postgres`, kein `wms`, kein
  `wfs`, kein `spatialite`** —, und ein Snippet, das so eine Ebene öffnet, bekam
  `isValid() == False` mit **leerem** Fehlertext, was wie eine falsche URI aussieht.
  Aus demselben Grund fehlte die SVG-Bibliothek: jedes Punktsymbol eines Stils
  zeichnete als „?". Beide Pfade werden jetzt in `chester/qgis_env.py` aufgelöst und
  im Harness gesetzt, **bevor** irgendetwas QGIS anfasst — die Provider-Registry ist
  ein Singleton, dessen Pfad der erste Zugriff festlegt; `setPluginPath` danach und
  `QGIS_PLUGINPATH` bleiben nachweislich wirkungslos.
- **Die 3D-HTML-Ansichten sagen, welche Hosts sie beim Öffnen noch brauchen**
  (`needs_online`). Die *Daten* stecken in der Datei, die *Bibliothek* nicht: beide
  Ansichten holen three.js bzw. maplibre-gl von `unpkg.com`, die MapLibre-Variante
  zusätzlich die Kacheln von `a.tile.openstreetmap.org`. Fehlt der Host, öffnet sich
  eine **leere Seite** — nachgemessen an einem toten Host; die einzige Spur ist ein
  `ReferenceError` in der Browser-Konsole, nichts auf der Seite und nichts im
  Rückgabewert. Für einen Agenten, dessen Zusage „läuft lokal" lautet, gehört das in
  die Antwort und nicht in eine Fußnote. **Die Seite selbst sagt es jetzt auch**: statt
  des leeren Fensters erscheint ein lesbarer Hinweis, welcher Host fehlt, dass das
  Modell in der Datei intakt ist und dass QGIS Desktop der Ausweg wäre. Der Guard
  läuft *vor* dem Hauptskript — dahinter käme er nie zum Zug, weil dieses beim ersten
  Zugriff auf die fehlende Bibliothek abbricht.
- **`fetch_lod2` sagt jetzt, was es *nicht* liefert.** Sein Ergebnis ist ein flacher
  Grundriss mit einer Höhen*zahl*, kein 3D-Körper; wer eine 3D-Ansicht will, muss
  dieselbe bbox über `fetch_cityjson` erneut holen (die Kacheln liegen dann im Cache).
  Ohne diesen Wegweiser lief ein Lauf in die Sackgasse: er erkannte richtig, dass
  `render_buildings_3d` CityJSON braucht — und lieferte statt eines zweiten Abrufs eine
  2D-Choroplethe (`city3d-regensburg-dom-height`).
- **Ein abgestürzter Lauf war nicht bewertbar.** `read_trace` nimmt jetzt das
  gestreamte Protokoll als zweite Quelle und spricht den Abbruch *als* Antwort aus —
  ein Leerstring läse sich für den Judge wie „das Modell hat nichts gesagt", genau die
  Verwechslung, gegen die die Guards aus 0.1.2 gebaut wurden.
- `chester.__version__` stand seit 0.1.0 still, während `pyproject.toml` weiterzählte.

## [0.1.2] — 2026-08-16

### Hinzugefügt

- **Luftbild als Hintergrund** (`chester/dop.py`: `aerial_backdrop_png`). Ein
  Hintergrund will ein *Bild*, keine Daten: ein WMS-`GetMap` sind 70 KB in 0,3 s
  gegen 18–91 MB für eine einzelne Datenkachel. Genutzt von der visuellen Prüfung
  und der Bodenplatte des 3D-Stadtmodells; `fetch_dop` bleibt der Weg für alles,
  was ausgewertet werden soll.
- **Befliegungsjahr aus Kachelnamen** (`acquisition_years`) — bei Luftbildern ist
  die Aktualität die halbe Aussage, und die Quellen schreiben sie in den Dateinamen.
- **Aufwandskennzahlen im Benchmark.** Neben der Tool-Coverage (*Reichweite*) misst
  `testprompt.tool_effort` jetzt die *Kosten* eines Laufs: Aufrufe, verschiedene
  Werkzeuge, Aufrufe je geplantem Schritt und nicht eingeplante Werkzeuge. Drei
  erwartete Tools in dreißig Aufrufen waren vorher 100 %. Bewusst **ohne
  Schwellenwert** — an 36 archivierten Läufen kalibriert, die Aufrufzahl trennt
  Bestehen und Scheitern kaum (Median 14 zu 13). Details in
  [`doc/agent-test-prompts.md`](./doc/agent-test-prompts.md).
- **`./check.sh`** — ein Einstiegspunkt für „ist es grün": Lint-Zählung,
  Strukturtests, Unit-Tests. `--full` nimmt die Netz- und QGIS-Schichten dazu.
- **Strukturtests** (`tests/test_structure.py`) — Fitness-Funktionen über den
  *Quelltext* statt über das Verhalten: Import-Verträge, Capability-Verdrahtung,
  Dateigrößen- und Lint-Ratschen gegen eine eingecheckte Baseline.
- **`./mutate.sh`** — Mutationstests für einzelne Module, um Testgüte statt
  Testabdeckung zu messen.
- **[`doc/code-map.md`](./doc/code-map.md)** — ein Eintrag je Modul: was es tut,
  welche Entscheidung es festhält, wo die Fallen liegen.

### Geändert

- **SelmaKit 0.1.26** (von 0.1.25), mit pydantic-ai 2.31. Drei sichtbare Folgen:
  Skills sind **deferred capabilities** — im Prompt stehen nur Name und
  Beschreibung, den Rezepttext holt das Modell bei Bedarf; die Datei-Werkzeuge
  laufen **sandboxed** gegen das Zustandsverzeichnis; **Tracing ist opt-in** über
  einen `tracing`-Block in der Konfiguration. `start.sh` startet folglich keinen
  Tracing-Container mehr, sondern nur noch Gateway und Dashboard.
- **Der Schnappschuss der visuellen Prüfung zeichnet die Ergebnisebene deutlicher**
  (kräftigere Linien) und bekommt immer einen Kartenausschnitt, auch bei einer
  Ebene mit einem einzigen Objekt.
- **Testgüte statt Testabdeckung** in den Kernmodulen: die Plausibilitätsbänder,
  die Platzhalter- und Bereichsprüfungen der Validierung, die Ebenenbezeichnungen
  der Verwaltungsgliederung und die **Löschentscheidung** des GeoCache sind jetzt
  wertgenau festgenagelt — gefunden über Mutationstests, nicht über Abdeckung.
- Lint- und Typbefunde von 61 bzw. 65 auf **je 0**; jede begründete Ausnahme steht
  als `# noqa: <regel>  # <grund>` im Code und bleibt damit im Diff sichtbar.

### Behoben

- **Die visuelle Validierung war blind für Fehlplatzierung** — die Fehlerklasse,
  für die sie gebaut wurde. Vier stille Defekte, alle mit derselben Form: ein
  Fehlschlag, der wie ein Erfolg aussieht.
  1. Der Luftbild-WMS antwortet außerhalb seiner Abdeckung nicht mit einem Fehler,
     sondern mit HTTP 200 und einem reinweißen Bild. Das galt als Treffer und
     unterdrückte den OSM-Rückfall — genau im Fall, den ein CRS-Fehler erzeugt.
  2. OpenStreetMap lieferte `403`-Kacheln, weil der voreingestellte User-Agent
     nicht identifizierend ist; sie wurden wortlos ins Bild eingebaut.
  3. Die Basiskarte lag bei gleichem `zorder` **über** den Daten.
  4. Eine Ebene mit einem Objekt hatte keinen Kartenausschnitt.

  Wirkung, an denselben Szenarien gemessen: Das Vision-Modell urteilte vorher
  richtig, aber mit erfundener Begründung („Lücken zwischen Polygonen"), nachher
  benennt es den CRS-Fehler. Hintergrund in
  [`doc/visual-validation.md`](./doc/visual-validation.md) §7.
- **Das voreingestellte Vision-Modell war ein Textmodell.** Jede frische
  Installation bekam damit eine visuelle Prüfung, die beim ersten Einsatz mit
  `404` abbrach.
- `region_profile` fiel bei einem unbekannten Ländercode auf ein Profil zurück,
  statt die Vorgabe zu verwenden.
- Ein frischer Klon war rot: mehrere Strukturtests lasen Dateien, die absichtlich
  nicht Teil der Veröffentlichung sind. Sie überspringen jetzt, statt zu scheitern
  — die Prüfung gilt der Arbeitskopie, nicht dem Klon.

## [0.1.1] und davor

Aufbau von Chester bis zur vollständigen Werkzeugkette: Datenrecherche
(Geokodierung, OSM, STAC, DGM1, DOP, LoD2, amtliche Grenzen für DE/CH/AT,
Statistik, GTFS, LiDAR, WFS/WMS), QGIS-Werkzeugkasten, Vektor- und Rasteranalyse,
Spektralindizes, erzwingende Validierung, HTML-Karten, interaktive 3D-Stadtmodelle,
Steuerung von QGIS Desktop, Langzeitgedächtnis und neun Laufzeit-Skills. Diese
Phase ist nicht im Einzelnen protokolliert; die Funktionsübersicht steht in
[`doc/features.md`](./doc/features.md).

# Anleitung: LKW-Lieferungen in Fabric Real-Time Intelligence

Diese Anleitung führt dich in zwei Teilen durch die Übung. **Teil A** reicht für einen ersten
Erfolg (Daten laden, mit KQL abfragen, Dashboard bauen). **Teil B** macht daraus einen echten
Datenstrom, der live ankommt.

> Die Bezeichnungen in der Fabric-Oberfläche können sich leicht unterscheiden (Sprache, neue
> Versionen). Wenn ein Button anders heißt, suche nach dem Sinn: Eventhouse, KQL-Datenbank,
> KQL-Abfrageset, Echtzeit-Dashboard, Eventstream.

Schätzung: Teil A etwa 1,5 bis 2 Stunden, Teil B etwa 1 Stunde.

---

## 0. Vorbereitung

1. **Zugang prüfen:** Öffne Fabric (app.fabric.microsoft.com) und prüfe, ob du noch einen
   Arbeitsbereich mit Kapazität hast. Falls der Zugang aus der Weiterbildung abgelaufen ist,
   kann eine Testkapazität helfen, wenn sie für dein Konto verfügbar ist. Das siehst du in den
   Kontoeinstellungen oder beim Anlegen eines Arbeitsbereichs.
2. **Screenshots früh machen.** Falls der Zugang bald endet, sind die Screenshots und der Export
   des Dashboards (Schritt 6) das Wichtigste, was du behältst.
3. **Daten erzeugen** (in VS Code, Terminal im Projektordner):
   ```bash
   python3 scripts/generate_lkw_daten.py batch --days 7 --out data/lkw_events.csv
   ```
   Die Zeitstempel reichen von heute rückwärts. Erzeuge die Datei deshalb am Tag der Übung neu,
   damit der Zeitfilter "letzte 7 Tage" im Dashboard Daten findet.

---

## Teil A: Daten laden, abfragen, Dashboard

### 1. Eventhouse anlegen
1. Im Arbeitsbereich: **Neues Element** (New item) → **Eventhouse**.
2. Name: `eh_lkw_logistik`. Fabric legt automatisch eine **KQL-Datenbank** mit demselben Namen an.

📸 **Screenshot 01:** Das Eventhouse mit der leeren KQL-Datenbank.

### 2. CSV in eine Tabelle laden
1. KQL-Datenbank öffnen → **Get data** (Daten abrufen) → **Local file** (Lokale Datei).
2. **Neue Tabelle** `LkwEvents`, Datei `data/lkw_events.csv` hochladen.
3. Auf der Seite "Inspect": **Erste Zeile ist Spaltenüberschrift** aktivieren. Prüfe die
   Datentypen: `event_time` muss `datetime` sein, `speed_kmh`, `distance_remaining_km`,
   `delay_minutes`, `load_t`, `planned_duration_min` sollten `real` sein, der Rest `string`.
4. **Finish**. Danach prüfst du die Anzahl:
   ```kusto
   LkwEvents | count
   ```
   Du solltest etwa **16.500 Zeilen** sehen (genau hängt vom Erzeugungszeitpunkt ab).

📸 **Screenshot 02:** Die Tabellenvorschau mit den Spalten und Datentypen.

### 3. Mit KQL abfragen
1. In der KQL-Datenbank: **Explore your data** oder **Neues verwandtes Element → KQL-Abfrageset**.
   Name: `qs_lkw_abfragen`.
2. Kopiere die Abfragen aus `kql/02_abfragen.kql` und führe sie **einzeln** aus. Dein Cursor muss
   in der Abfrage stehen. Abfragen sind durch Leerzeilen getrennt.
3. Schau dir an, was jede Abfrage macht, und lies die Kommentare. Besonders wichtig:
   - Abfrage 3 (`arg_max`): neuester Stand je LKW
   - Abfrage 5 (`let`, `arg_min`, `countif`): Pünktlichkeit je Route
   - Abfrage 7 (`hourofday`, `render columnchart`): zwei Spitzen bei den Staus
   - Abfrage 8 (`bin`, `render timechart`): Zeitreihe

📸 **Screenshots 03 bis 05:** Abfrage 3 (aktueller Stand), Abfrage 5 (Pünktlichkeit je Route) und
Abfrage 7 (Staus nach Tageszeit) mit Ergebnis und Diagramm.

### 4. Echtzeit-Dashboard bauen
1. Im Abfrageset oder im Arbeitsbereich: **Neues Element → Echtzeit-Dashboard** (Real-Time Dashboard).
   Name: `rtd_lkw_dashboard`.
2. **Add data source** (Datenquelle hinzufügen) → **KQL Database** → deine Datenbank auswählen.
3. **Parameter anlegen:** **Manage** → **Parameters** → **Time range** (Zeitbereich). Er stellt
   `_startTime` und `_endTime` bereit.
4. **Kacheln** (Add tile / New tile). Jede Kachel enthält eine Abfrage und ein Visual. Beginne
   mit diesen sieben und gib jeder Abfrage den Zeitfilter (`| where event_time between
   (_startTime .. _endTime)` direkt nach `LkwEvents`):

   | Kachel | Abfrage | Visual |
   |---|---|---|
   | Pünktlichkeit gesamt | Abfrage 6, Spalte `Puenktlichkeit_Prozent` | Stat (Kennzahl) |
   | Mittlere Verspätung (min) | Abfrage 6, Spalte `Mittel_Verspaetung_min` | Stat |
   | LKW nach Status | Abfrage 4 | Kreisdiagramm |
   | Pünktlichkeit je Route | Abfrage 5 | Balken oder Tabelle |
   | Staus nach Tageszeit | Abfrage 7 | Säulen |
   | Verspätung im Zeitverlauf | Abfrage 8 | Zeitreihe |
   | Stark verspätete LKW jetzt | Abfrage 10 | Tabelle |

   Bei den Abfragen 4, 6 und 10 gilt: Der Zeitfilter muss **vor** `arg_max` oder `arg_min` stehen.
5. **Automatische Aktualisierung:** Unter **Manage** gibt es eine Einstellung zur automatischen
   Aktualisierung (Auto refresh). Wähle ein kurzes Intervall, damit das Dashboard im Teil B live wirkt.

📸 **Screenshot 06:** Das fertige Dashboard (ganze Seite).
📸 **Screenshot 07:** Eine Kachel im Bearbeitungsmodus mit Abfrage.

### 5. Optional: Power-BI-Bericht auf dieselben Daten
Im Eventhouse oder in der KQL-Datenbank gibt es die Möglichkeit, einen **Power-BI-Bericht** zu
erstellen. In Power BI Desktop findest du die Quelle auch unter **Daten abrufen → Eventhouse /
KQL-Datenbank**. Das zeigt den Unterschied zwischen dem Echtzeit-Dashboard (schnell, KQL-Kacheln)
und Power BI (Datenmodell, DAX, Berichtsseiten).

📸 **Screenshot 08:** Der Power-BI-Bericht.

### 6. Exportieren, was du behalten willst
- **Dashboard exportieren:** Im Dashboard unter **Manage → Datei herunterladen**. Lege die
  JSON-Datei in `fabric/rtd_lkw_dashboard.json` ab. Fabric warnt, dass das Format keine
  Vertraulichkeitsbezeichnung exportiert. Für Übungsdaten ist das unkritisch.
  Prüfe die Datei vor dem Einchecken auf Cluster-URLs, Datenbank-IDs und Namen, die du nicht
  veröffentlichen möchtest, und ersetze sie durch Platzhalter.
- **Dashboard wieder importieren:** Neues Echtzeit-Dashboard anlegen, **Manage → Durch Datei
  ersetzen**. Danach sind die Kacheln noch mit der alten Datenquelle verbunden ("Network error").
  Unter **Datenquellen → Plus → Eventhouse** die neue KQL-Datenbank hinzufügen und jede Kachel über
  den Bearbeiten-Modus auf diese Datenquelle umstellen. Setze außerdem den **Standardwert** des
  Zeitparameters (**Manage → Parameter**), zum Beispiel auf "Letzte 1 Stunde".
- **KQL-Abfragen:** liegen schon in `kql/02_abfragen.kql`. Ergänze eigene.

---

## Teil B: Live-Daten über einen Eventstream

Hier schickt das Skript laufend Ereignisse in Fabric. Das Dashboard aktualisiert sich dann von selbst.

### 7. Eventstream anlegen
1. **Neues Element → Eventstream**, Name: `es_lkw_live`.
2. **Add source** (Quelle hinzufügen) → **Custom endpoint** (Benutzerdefinierter Endpunkt).
   Name: `lkw_simulator`. **Hinzufügen**. Das Häkchen "schema-aware eventstream (Preview)" beim
   Anlegen des Eventstreams bleibt **leer**. Fabric legt den Stream `es_lkw_live-stream` selbst an.
3. Klicke die Quelle an. Im Bereich **Details** gibt es mehrere Registerkarten (**Event Hub**,
   AMQP, Kafka). Wähle **Event Hub**. Dort stehen die Zugangsdaten:
   - **Connection string – primary key** (Verbindungszeichenfolge)
   - **Event hub name** (steht oft auch im Connection String als `EntityPath=...`)

### 8. Zugangsdaten sicher setzen
Setze sie **nur in deinem Terminal**, nie in eine Datei im Projekt und nie in GitHub:
```bash
# macOS / Linux
export EVENTHUB_CONNECTION_STRING="Endpoint=sb://...;SharedAccessKeyName=...;SharedAccessKey=...;EntityPath=..."
export EVENTHUB_NAME="es_..."      # nur nötig, wenn EntityPath nicht im String steht
```
```powershell
# Windows (PowerShell), die Werte per Kopieren-Symbol in Fabric übernehmen
$env:EVENTHUB_CONNECTION_STRING = "Endpoint=sb://...;SharedAccessKeyName=...;SharedAccessKey=...;EntityPath=..."
$env:EVENTHUB_NAME = "es_..."
```
Die Werte stehen in Fabric unter **Details → SAS-Schlüsselauthentifizierung** der Quelle. Nimm die
Zeile **Verbindungszeichenfolge – Primärschlüssel** und den **Event-Hub-Namen**. Kopiere mit dem
Kopieren-Symbol und tippe nichts ab. Prüfe, ohne den Schlüssel anzuzeigen:
```powershell
$env:EVENTHUB_CONNECTION_STRING -like "*SharedAccessKey=*"   # muss True ergeben
```
Mache keine Screenshots, auf denen die Zeichenfolge im Terminal sichtbar ist (vorher `cls`).
Die Zugangsdaten sind wie ein Passwort. Poste sie nirgendwo, auch nicht im Chat. Wenn du sie
versehentlich veröffentlichst, erzeuge im Eventstream neue Schlüssel oder lösche die Quelle.

### 9. Ziel hinzufügen: Eventhouse
1. Klicke im Eventstream auf das **Plus (+)** rechts neben dem Stream → **Ziel hinzufügen** →
   **Eventhouse**. Wähle **Direct ingestion** (Direkte Erfassung).
2. Arbeitsbereich, Eventhouse `eh_lkw_logistik` und KQL-Datenbank auswählen. Je nach Formularversion
   gibt es hier schon das Feld **KQL-Zieltabelle** (`LkwEvents`) und das **Eingabedatenformat**
   (**Json**). Das Tabellenfeld lädt manchmal langsam, warte einige Sekunden.
3. **Speichern**, dann **Veröffentlichen**.
4. Falls das Formular keine Tabelle abgefragt hat: In der **Live-Ansicht** am Eventhouse-Knoten auf
   **Configure** klicken. Es öffnet sich der Get-data-Assistent. Dort die vorhandene Tabelle
   `LkwEvents` wählen, im Schritt "Inspect" das Format **JSON** und **Finish**. (Nach der
   Dokumentation von Microsoft Learn ist das der Ablauf der direkten Erfassung.)
5. Die Spaltenzuordnung passt automatisch, weil die Namen übereinstimmen. Falls nicht, nimm das
   Mapping `LkwEventsMapping` aus `kql/01_tabelle_anlegen.kql`.

📸 **Screenshot 09:** Der Eventstream mit Quelle → Stream → Ziel.

### 10. Simulator starten
```bash
pip install -r requirements.txt
python3 scripts/generate_lkw_daten.py live --interval 5
```
Unter Windows nimm durchgehend `py`, auch für pip (`py -m pip install -r requirements.txt`).
Sonst landet das Paket in einem anderen Python als dem, das das Skript startet.
Probelauf ohne Senden: `python3 scripts/generate_lkw_daten.py live --dry-run --ticks 3`.
Pro Takt erscheint eine Zeile wie "Tick 1: 25 Ereignisse gesendet". Der Simulator läuft ohne
`--ticks` unbegrenzt. Beende ihn mit **Strg+C**, wenn du fertig bist.

### 11. Prüfen, ob die Daten ankommen
```kusto
LkwEvents
| where event_time > ago(5m)
| summarize Ereignisse = count()
```
Eine Zahl größer als null heißt: Der Strom läuft. Abfrage 11 aus `02_abfragen.kql` zeigt das Alter
des letzten Ereignisses. Öffne nun das Dashboard mit automatischer Aktualisierung und beobachte,
wie sich die Werte verändern.

📸 **Screenshot 10:** Das Dashboard im Live-Betrieb (idealerweise zwei Aufnahmen mit einigen
Minuten Abstand, auf denen sich die Zahlen ändern).

### 12. Aufräumen
- Simulator mit Strg+C beenden.
- Im Eventstream die Quelle oder den Eventstream anhalten oder löschen.
- Prüfe, ob die Kapazität weiterläuft und Kosten verursacht. In einer Weiterbildungsumgebung ist
  das meist kein Thema, bei einer eigenen Kapazität aber schon.

---

## Typische Stolpersteine (aus der Praxis)

| Problem | Ursache und Lösung |
|---|---|
| Echtzeit-Dashboard: Abfrage mit `_startTime` ist rot unterstrichen | Die Variablen gibt es nur im Dashboard, nicht im Abfragefenster. Dort ohne Zeitfilter testen. |
| Parameter anlegen: "Dieser Parametervariablenname ist bereits vorhanden" | `_startTime` und `_endTime` gehören zum eingebauten Zeitparameter. Statt eines neuen Parameters den vorhandenen verwenden und dessen Standardwert ändern. |
| Kacheln zeigen "Keine Ergebnisse" oder wieder den alten Zeitraum | Der Standardwert des Zeitparameters steht noch auf einem festen alten Zeitraum. Unter **Manage → Parameter** auf "Letzte 1 Stunde" setzen und speichern. |
| Nach dem Import: "Network error" bei allen Kacheln | Die Kacheln zeigen auf die alte Datenquelle. Neue Datenquelle hinzufügen und die Kacheln umstellen. |
| "Fehler beim Veröffentlichen von Topologieänderungen", `StatusCode: 0` | Trat auf, als die Lab-Zeit schon abgelaufen war. In einer laufenden Session erneut versuchen. |
| Eventhouse-Ziel: "Für die Funktionalität dieses Vorgangs fehlt eine Eingabe" | Ein Pflichtfeld unter dem sichtbaren Bereich fehlte (KQL-Zieltabelle). Das Fenster ganz nach unten scrollen und warten, bis die Tabellenliste geladen ist. |
| Simulator: "Bitte zuerst installieren: pip install azure-eventhub" | Paket liegt in einem anderen Python. Unter Windows `py -m pip install -r requirements.txt` verwenden. |
| Simulator: `SharedAccessKey must be present` | Die Verbindungszeichenfolge ist unvollständig oder noch ein Platzhalter. Die Zeile **Verbindungszeichenfolge – Primärschlüssel** komplett kopieren und mit `-like "*SharedAccessKey=*"` prüfen. |
| `python` meldet "Python was not found" (Windows) | Der App-Ausführungsalias des Microsoft Stores fängt den Befehl ab. `py` verwenden oder den Alias in den Windows-Einstellungen ausschalten. |
| Warndreieck am Eventhouse-Ziel | Das Ziel ist noch nicht konfiguriert oder nicht veröffentlicht. |

---

## Dokumentieren und auf GitHub ablegen

1. Lege die Screenshots mit den Nummern oben in `docs/img/` ab, zum Beispiel `01-eventhouse.png`.
2. Öffne die **README.md** und hake in der Liste "Was ich umgesetzt habe" nur das an, was du
   wirklich gemacht hast. Streiche, was du nicht gemacht hast.
3. Prüfe, dass die Bildverweise in der README zu den Dateinamen in `docs/img/` passen.
4. Auf GitHub: neues Repository, Dateien hochladen (Ordner einzeln ziehen, wie beim dbt-Projekt,
   und beachte, dass versteckte Ordner wie `.github` nicht hochladbar sind; hier gibt es keine).
5. Prüfe vor dem Hochladen, dass **keine Zugangsdaten** in einer Datei stehen und dass die
   Screenshots keine Firmen- oder Personendaten zeigen, die du nicht zeigen willst (Arbeitsbereichsnamen,
   E-Mail-Adresse oben rechts).

---

## Selbsttest: Das solltest du nach der Übung erklären können

1. **Wozu dient ein Eventstream?** Er nimmt Ereignisse aus Quellen entgegen, kann sie
   transformieren und leitet sie an Ziele wie ein Eventhouse oder ein Lakehouse weiter.
2. **Was ist ein Eventhouse?** Ein Behälter für eine oder mehrere KQL-Datenbanken, optimiert für
   Zeitreihen- und Ereignisdaten mit schnellen Abfragen.
3. **Warum KQL für solche Daten?** KQL ist für große Mengen zeitbezogener Daten gebaut: Filtern
   nach Zeit, Zusammenfassen in Zeitfenstern (`bin`) und neueste Werte je Gruppe (`arg_max`) gehen
   kurz und schnell.
4. **Was macht `arg_max(event_time, *) by truck_id`?** Es liefert je LKW die Zeile mit dem
   jüngsten Zeitstempel, also den aktuellen Stand.
5. **Echtzeit-Dashboard oder Power BI?** Das Echtzeit-Dashboard zeigt KQL-Abfragen mit sehr
   kurzer Verzögerung und automatischer Aktualisierung. Power BI bietet Datenmodell, DAX, Beziehungen und
   komplexere Berichte.
6. **Wie berechnet sich OEE?** Verfügbarkeit × Leistung × Qualität. (In dieser Übung geht es um
   Lieferverspätungen. Die Logik, Zustände und Abweichungen live zu überwachen, lässt sich auf
   Maschinenzustände einer Produktion übertragen.)

# LKW-Lieferungen live überwachen: Praxis mit Microsoft Fabric Real-Time Intelligence

End-to-End Real-Time Streaming Pipeline mit Microsoft Fabric: Verspätungen und Zustände einer LKW-Flotte werden als Ereignisstrom erzeugt, in
Fabric (Eventhouse, KQL) abgefragt und in einem Echtzeit-Dashboard dargestellt.

> **Hinweis:** Alle Daten sind **synthetisch** und erfunden. Es gibt keinen Bezug zu einer echten
> Firma. Das Projekt ist eine Lernübung und kein produktives System. Die "Live-Daten" stammen aus
> einem Python-Simulator, nicht aus echten Fahrzeugen.

## Idee

Eine Flotte von 25 LKW fährt fiktive Strecken zwischen deutschen Städten. Alle 15 simulierten
Minuten meldet jeder LKW seinen Zustand (unterwegs, Stau, Pause, Störung, Entladung), seine
Geschwindigkeit, die Restentfernung und die **Verspätung gegenüber dem Plan**. Im Berufsverkehr
häufen sich Staus, gelegentlich gibt es Störungen. So entstehen Muster, die man mit KQL finden kann.

Die Logik (Zustände und Abweichungen laufend überwachen, Kennzahlen live darstellen) lässt sich auf
andere Bereiche übertragen, zum Beispiel auf Maschinenzustände in einer Produktion.

## Architektur

```
Python-Simulator (Teil B, live)
        │
        ▼
Eventstream (Custom endpoint)
        │
        ▼
Eventhouse / KQL-Datenbank ──▶ Echtzeit-Dashboard
        ▲
        │
CSV-Datei (Teil A, Get data)
```

Im echten Betrieb würden Telematikgeräte in den Fahrzeugen (über eine Plattform wie IoT Hub, Event
Hubs oder Kafka) die Rolle des Simulators übernehmen. Der Rest der Kette bliebe gleich.

## Inhalt

| Pfad | Inhalt |
|---|---|
| `scripts/generate_lkw_daten.py` | Datengenerator: `batch` schreibt eine CSV, `live` sendet an einen Eventstream |
| `kql/01_tabelle_anlegen.kql` | Tabellenschema und JSON-Mapping |
| `kql/02_abfragen.kql` | KQL-Abfragen für Analyse und Dashboard-Kacheln |
| `docs/ANLEITUNG.md` | Schritt-für-Schritt-Anleitung für Fabric, mit Stolpersteinen |
| `docs/img/` | Screenshots |
| `fabric/rtd_lkw_dashboard.json` | Export des Echtzeit-Dashboards (IDs durch Platzhalter ersetzt) |

## Datenmodell (Tabelle `LkwEvents`)

| Spalte | Bedeutung |
|---|---|
| `event_time` | Zeitpunkt (UTC) |
| `truck_id`, `trip_id` | LKW und Fahrt |
| `route`, `origin`, `destination` | Strecke |
| `status` | Unterwegs, Stau, Pause, Störung, Entladung |
| `speed_kmh`, `distance_remaining_km` | Geschwindigkeit und Restentfernung |
| `delay_minutes` | Verspätung gegenüber Plan (positiv = zu spät) |
| `load_t`, `planned_duration_min` | Ladung und geplante Dauer |

## Kennzahlen

- **Pünktlichkeit:** Anteil der Fahrten, die höchstens 15 Minuten nach Plan ankommen
- **Mittlere Verspätung** je Route und im Zeitverlauf
- **Staus nach Tageszeit** (Spitzen im Berufsverkehr)
- **Aktueller Stand je LKW** und stark verspätete Fahrten

## So läuft es

```bash
python3 scripts/generate_lkw_daten.py batch --days 7 --out data/lkw_events.csv   # Daten erzeugen
python3 scripts/generate_lkw_daten.py live --dry-run --ticks 3                    # Probelauf Live-Modus
```
Unter Windows heißt der Befehl oft `py` statt `python3`. Die Einrichtung in Fabric steht in
[docs/ANLEITUNG.md](docs/ANLEITUNG.md).

## Was ich umgesetzt habe

Teil A und Teil B habe ich in zwei getrennten, zeitlich begrenzten Lab-Sessions in Fabric gebaut.
Deshalb unterscheiden sich die Dashboard-Screenshots: Teil A zeigt eine geladene CSV (7 Tage),
Teil B zeigt Live-Daten aus dem Simulator.

- [x] Eventhouse und KQL-Datenbank angelegt
- [x] Tabelle `LkwEvents` und JSON-Mapping per KQL angelegt
- [x] CSV in die Tabelle geladen (Teil A, 16.533 Ereignisse)
- [x] Abfragen mit KQL erstellt (u. a. `arg_max`, `arg_min`, `countif`, `bin`)
- [x] Echtzeit-Dashboard mit vier Kacheln und Zeitparameter gebaut
- [x] Eventstream mit Custom endpoint und Eventhouse-Ziel (Direct ingestion) eingerichtet
- [x] Python-Simulator sendet Live-Daten, das Dashboard zeigt sie fast in Echtzeit (Teil B)
- [ ] Power-BI-Bericht auf der KQL-Datenbank (nicht umgesetzt)
- [ ] Anomalieerkennung mit KQL (nicht umgesetzt)

## Screenshots

### Teil A: Daten laden und abfragen

![Eventhouse](docs/img/01-eventhouse.png)

*01: Eventhouse mit KQL-Datenbank*

![Tabellenvorschau](docs/img/02-tabellenvorschau.png)

*02: Tabelle `LkwEvents` mit Spalten und Beispielzeilen*

![Anzahl nach CSV-Import](docs/img/02a-anzahl-csv.png)

*02a: 16.533 Ereignisse nach dem CSV-Import*

![Aktueller Stand je LKW](docs/img/03-aktueller-stand-lkw.png)

*03: Aktueller Stand je LKW (`arg_max`)*

![Anzahl je Status](docs/img/03a-anzahl-je-status.png)

*03a: Ereignisse je Status*

![Staus pro Stunde](docs/img/04-staus-pro-stunde.png)

*04: Staus pro Stunde*

![Pünktlichkeit je Route](docs/img/05-puenktlichkeit-je-route.png)

*05: Pünktlichkeit je Route (`arg_min` je Fahrt, `countif`)*

![Dashboard Teil A](docs/img/06-dashboard-teil-a.png)

*06: Echtzeit-Dashboard mit CSV-Daten (Teil A)*

![Kachel bearbeiten](docs/img/07-kachel-bearbeiten.png)

*07: Eine Dashboard-Kachel im Bearbeitungsmodus*

### Teil B: Live-Daten über den Eventstream

![Eventstream live](docs/img/09-eventstream-live.png)

*09: Eventstream im Live-Betrieb: Custom endpoint → Stream → Eventhouse*

![Ereignisanzahl 1](docs/img/09a-live-count.png)

*09a: `count` nach einigen Minuten (2.878)*

![Ereignisanzahl 2](docs/img/09b-live-count-spaeter.png)

*09b: eine Minute später (3.553), der Strom wächst*

![Dashboard live](docs/img/10a-dashboard-live.png)

*10a: Dashboard im Live-Betrieb (Zeitbereich: letzte Stunde)*

![Dashboard live, später](docs/img/10b-dashboard-live-spaeter.png)

*10b: Wenige Minuten später. Pünktlichkeit und Verteilung der Zustände haben sich verändert.*

## Was ich dabei gelernt habe

- Bei **Direct ingestion** im Eventstream wird die Zieltabelle über **Configure** festgelegt, nachdem
  der Eventstream veröffentlicht wurde.
- Der Zeitparameter eines Echtzeit-Dashboards (`_startTime`, `_endTime`) braucht einen sinnvollen
  **Standardwert**. Ein fester alter Zeitraum zeigt bei Live-Daten keine Ergebnisse.
- Beim Import einer Dashboard-JSON in eine neue Umgebung muss die **Datenquelle neu verbunden** werden.
- Zugangsdaten für den Eventstream gehören nur in Umgebungsvariablen im Terminal.

## Grenzen

- Die Daten sind simuliert und stark vereinfacht (keine Karten, keine echten Telematikdaten).
- Der Datenstrom ist klein. Aussagen zur Leistung bei großen Datenmengen sind damit nicht möglich.
- Die Übung ersetzt keine Produktionserfahrung mit Streaming-Systemen.
- Die Dashboard-JSON enthält Platzhalter statt echter Arbeitsbereichs-IDs. Nach dem Import ist die
  Datenquelle neu zu setzen.

## Quellen

- Microsoft Learn: Fabric Real-Time Intelligence, Eventstreams (Custom endpoint, Eventhouse-Ziel) und Echtzeit-Dashboards

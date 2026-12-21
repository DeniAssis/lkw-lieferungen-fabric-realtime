#!/usr/bin/env python3
"""Synthetische LKW-Lieferdaten für eine Fabric-Real-Time-Intelligence-Übung.

Alle Daten sind erfunden. Es gibt keinen Bezug zu einer echten Firma.

Zwei Betriebsarten:
  batch  Schreibt eine CSV-Datei (oder JSON Lines) mit dem Verlauf der letzten Tage.
         Zum Hochladen in eine KQL-Datenbank (Get data -> Local file).
  live   Sendet laufend Ereignisse an einen Eventstream (Custom endpoint, Event-Hub-Protokoll).
         Braucht:  pip install azure-eventhub
         und die Umgebungsvariablen EVENTHUB_CONNECTION_STRING (und ggf. EVENTHUB_NAME).

Beispiele:
  python scripts/generate_lkw_daten.py batch --days 7 --out data/lkw_events.csv
  python scripts/generate_lkw_daten.py live --dry-run --ticks 3
  python scripts/generate_lkw_daten.py live --interval 5
"""
import argparse
import csv
import json
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone

TICK_MIN = 15            # simulierte Minuten pro Ereignis und LKW
PLAN_SPEED = 70.0        # km/h, Planungsgeschwindigkeit
ETA_SPEED = 72.0         # km/h, Geschwindigkeit für die ETA-Schätzung
PAUSE_AFTER_MIN = 270    # 4,5 Stunden Lenkzeit
PAUSE_MIN = 45

# (Route, Start, Ziel, Kilometer): fiktive Beispielstrecken
ROUTES = [
    ("R01", "Hamburg", "Berlin", 290),
    ("R02", "Berlin", "Leipzig", 190),
    ("R03", "Leipzig", "Nürnberg", 280),
    ("R04", "Nürnberg", "München", 170),
    ("R05", "München", "Stuttgart", 230),
    ("R06", "Stuttgart", "Frankfurt", 210),
    ("R07", "Frankfurt", "Köln", 190),
    ("R08", "Köln", "Dortmund", 95),
    ("R09", "Dortmund", "Hannover", 210),
    ("R10", "Hannover", "Hamburg", 150),
    ("R11", "München", "Kempten", 125),
    ("R12", "Kempten", "Stuttgart", 190),
]

FIELDS = [
    "event_time", "truck_id", "trip_id", "route", "origin", "destination",
    "status", "speed_kmh", "distance_remaining_km", "delay_minutes",
    "load_t", "planned_duration_min",
]


def planned_minutes(distance_km: float) -> float:
    drive = distance_km / PLAN_SPEED * 60
    return round(drive + int(drive // PAUSE_AFTER_MIN) * PAUSE_MIN, 1)


class Truck:
    def __init__(self, number: int, rng: random.Random, start_delay_ticks: int):
        self.id = f"LKW-{number:02d}"
        self.rng = rng
        self.idle_ticks = start_delay_ticks
        self.trip_counter = 0
        self.trip = None
        self.elapsed = 0
        self.driven = 0
        self.pause_left = 0
        self.stau_left = 0
        self.stoerung_left = 0
        self.unload_left = 0

    def _start_trip(self):
        route, origin, dest, km = self.rng.choice(ROUTES)
        self.trip_counter += 1
        self.trip = {
            "trip_id": f"{self.id}-{self.trip_counter:04d}",
            "route": route, "origin": origin, "destination": dest,
            "distance": float(km), "remaining": float(km),
            "planned": planned_minutes(km),
            "load_t": round(self.rng.uniform(8, 24), 1),
        }
        self.elapsed = 0
        self.driven = 0
        self.pause_left = self.stau_left = self.stoerung_left = self.unload_left = 0

    def _p_stau(self, hour_local: int) -> float:
        return 0.06 if (6 <= hour_local <= 9 or 15 <= hour_local <= 18) else 0.015

    def step(self, sim_time: datetime, event_time: datetime):
        """Ein Zeitschritt. Gibt ein Ereignis (dict) oder None zurück (LKW wartet auf Start)."""
        if self.idle_ticks > 0:
            self.idle_ticks -= 1
            return None
        if self.trip is None:
            self._start_trip()
        t = self.trip
        rng = self.rng
        hour_local = (sim_time.hour + 1) % 24

        if self.unload_left > 0:
            status, speed = "Entladung", 0.0
            self.unload_left -= 1
            self.elapsed += TICK_MIN
            ev = self._event(event_time, status, speed)
            if self.unload_left == 0:
                self.trip = None
            return ev

        if self.stoerung_left > 0:
            status = "Störung"
            self.stoerung_left -= 1
        elif self.stau_left > 0:
            status = "Stau"
            self.stau_left -= 1
        elif self.pause_left > 0:
            status = "Pause"
            self.pause_left -= 1
            if self.pause_left == 0:
                self.driven = 0
        elif self.driven >= PAUSE_AFTER_MIN:
            status = "Pause"
            self.pause_left = (PAUSE_MIN // TICK_MIN) - 1
        elif rng.random() < 0.003:
            status = "Störung"
            self.stoerung_left = rng.randint(4, 12) - 1
        elif rng.random() < self._p_stau(hour_local):
            status = "Stau"
            self.stau_left = rng.randint(1, 3) - 1
        else:
            status = "Unterwegs"

        if status == "Unterwegs":
            speed = min(84.0, max(55.0, rng.gauss(72, 6)))
        elif status == "Stau":
            speed = rng.uniform(8, 25)
        else:
            speed = 0.0

        if status in ("Unterwegs", "Stau"):
            t["remaining"] = max(0.0, t["remaining"] - speed * TICK_MIN / 60)
            self.driven += TICK_MIN
        self.elapsed += TICK_MIN

        if t["remaining"] <= 0:
            status, speed = "Entladung", 0.0
            self.unload_left = rng.randint(1, 3)
        return self._event(event_time, status, speed)

    def _event(self, event_time: datetime, status: str, speed: float) -> dict:
        t = self.trip
        rest_drive = t["remaining"] / ETA_SPEED * 60
        future_pauses = int((self.driven + rest_drive) // PAUSE_AFTER_MIN) * PAUSE_MIN
        delay = self.elapsed + rest_drive + future_pauses - t["planned"]
        return {
            "event_time": event_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "truck_id": self.id,
            "trip_id": t["trip_id"],
            "route": t["route"],
            "origin": t["origin"],
            "destination": t["destination"],
            "status": status,
            "speed_kmh": round(speed, 1),
            "distance_remaining_km": round(t["remaining"], 1),
            "delay_minutes": round(delay, 1),
            "load_t": t["load_t"],
            "planned_duration_min": t["planned"],
        }


def make_fleet(n_trucks: int, seed: int, max_stagger: int = 24):
    rng = random.Random(seed)
    fleet = []
    for i in range(1, n_trucks + 1):
        truck_rng = random.Random(rng.randint(0, 10**9))
        fleet.append(Truck(i, truck_rng, start_delay_ticks=rng.randint(0, max_stagger)))
    return fleet


def run_batch(args):
    end = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    end -= timedelta(minutes=end.minute % TICK_MIN)
    ticks = args.days * 24 * 60 // TICK_MIN
    start = end - timedelta(minutes=ticks * TICK_MIN)
    fleet = make_fleet(args.trucks, args.seed)
    rows = []
    for k in range(ticks):
        now = start + timedelta(minutes=k * TICK_MIN)
        for truck in fleet:
            ev = truck.step(now, now)
            if ev:
                rows.append(ev)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    if args.format == "csv":
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} Ereignisse für {args.trucks} LKW, {start:%Y-%m-%d %H:%M} bis {end:%Y-%m-%d %H:%M} UTC -> {args.out}")


def run_live(args):
    fleet = make_fleet(args.trucks, args.seed, max_stagger=2)
    sim_time = datetime.now(timezone.utc)
    producer = None
    if not args.dry_run:
        try:
            from azure.eventhub import EventData, EventHubProducerClient
        except ImportError:
            sys.exit("Bitte zuerst installieren:  pip install azure-eventhub")
        conn = os.environ.get("EVENTHUB_CONNECTION_STRING")
        if not conn:
            sys.exit("Umgebungsvariable EVENTHUB_CONNECTION_STRING fehlt (siehe docs/ANLEITUNG.md).")
        name = os.environ.get("EVENTHUB_NAME") or None
        producer = EventHubProducerClient.from_connection_string(conn, eventhub_name=name)
    sent = 0
    tick = 0
    try:
        while args.ticks == 0 or tick < args.ticks:
            real_now = datetime.now(timezone.utc)
            events = []
            for truck in fleet:
                ev = truck.step(sim_time, real_now)
                if ev:
                    events.append(ev)
            if args.dry_run:
                for ev in events[:3]:
                    print(json.dumps(ev, ensure_ascii=False))
            elif events:
                batch = producer.create_batch()
                for ev in events:
                    batch.add(EventData(json.dumps(ev, ensure_ascii=False)))
                producer.send_batch(batch)
            sent += len(events)
            tick += 1
            sim_time += timedelta(minutes=TICK_MIN)
            print(f"Tick {tick}: {len(events)} Ereignisse gesendet (gesamt {sent})", flush=True)
            if args.ticks == 0 or tick < args.ticks:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        if producer:
            producer.close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)

    b = sub.add_parser("batch", help="Verlauf als Datei schreiben")
    b.add_argument("--days", type=int, default=7)
    b.add_argument("--trucks", type=int, default=25)
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--format", choices=["csv", "jsonl"], default="csv")
    b.add_argument("--out", default="data/lkw_events.csv")
    b.set_defaults(func=run_batch)

    l = sub.add_parser("live", help="Ereignisse laufend an einen Eventstream senden")
    l.add_argument("--trucks", type=int, default=25)
    l.add_argument("--seed", type=int, default=42)
    l.add_argument("--interval", type=float, default=5.0, help="Sekunden zwischen zwei Sendungen")
    l.add_argument("--ticks", type=int, default=0, help="Anzahl Sendungen (0 = bis Strg+C)")
    l.add_argument("--dry-run", action="store_true", help="Nur ausgeben, nichts senden")
    l.set_defaults(func=run_live)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

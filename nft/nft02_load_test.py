"""NFT-02: wydajność REST API pod obciążeniem (Locust) z próbkowaniem docker stats.

Uruchamiać wyłącznie na lokalnej instancji. Wynikiem NFT-02 jest tylko profil domyślny (25 użytkowników,
przyrost 5/s, 3 min); krótszy --run-time służy do sprawdzenia samego skryptu.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from nft_common import (SETTINGS, LubeLoggerClient, create_vehicle_with_history, results_path,
                        write_json)

LICENSE_PLATE = "DW NFT02"
GAS_RECORDS = 100
REMINDERS = 30
CRITERIA = {
    "p95_ms_max": 500,
    "p99_ms_max": 1000,
    "error_rate_max_percent": 1.0,
    "throughput_min_rps": 15.0,
    "cpu_max_percent": 80.0,
    "memory_max_mb": 512.0,
}
LOCUSTFILE = Path(__file__).resolve().parent / "nft02_locustfile.py"
_SIZE_UNITS = {"B": 1 / 1024 / 1024, "KIB": 1 / 1024, "MIB": 1.0, "GIB": 1024.0, "KB": 1 / 1000,
               "MB": 1.0, "GB": 1000.0}


def parse_memory_mb(usage: str) -> float:
    """'123.4MiB / 7.6GiB' -> 123.4"""
    used = usage.split("/")[0].strip()
    match = re.match(r"([\d.]+)\s*([A-Za-z]+)", used)
    if not match:
        return float("nan")
    return float(match.group(1)) * _SIZE_UNITS.get(match.group(2).upper(), 1.0)


class DockerStatsSampler(threading.Thread):
    """Co ``interval`` sekund zapisuje CPU% i pamięć kontenera (docker stats --no-stream)."""

    def __init__(self, container: str, interval: float, output: Path) -> None:
        super().__init__(daemon=True)
        self.container = container
        self.interval = interval
        self.output = output
        self.samples: list[dict] = []
        self.error = ""
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            started = time.monotonic()
            try:
                completed = subprocess.run(
                    ["docker", "stats", "--no-stream", "--format", "{{json .}}", self.container],
                    capture_output=True, text=True, timeout=30, check=True)
                data = json.loads(completed.stdout.strip().splitlines()[0])
                self.samples.append({
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "cpu_percent": float(data["CPUPerc"].rstrip("%")),
                    "memory_mb": round(parse_memory_mb(data["MemUsage"]), 1),
                    "mem_usage_raw": data["MemUsage"],
                })
            except (subprocess.SubprocessError, OSError, ValueError, IndexError, KeyError) as error:
                self.error = str(error)
            self._stop_event.wait(max(0.0, self.interval - (time.monotonic() - started)))

    def stop(self) -> None:
        self._stop_event.set()

    def write_csv(self) -> None:
        with self.output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["timestamp", "cpu_percent", "memory_mb", "mem_usage_raw"])
            writer.writeheader()
            writer.writerows(self.samples)


def read_locust_stats(stats_csv: Path) -> list[dict]:
    with stats_csv.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def to_float(value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def evaluate(rows: list[dict], sampler: DockerStatsSampler) -> dict:
    endpoints = {}
    aggregated = None
    for row in rows:
        if row["Name"] == "Aggregated":
            aggregated = row
            continue
        p95 = to_float(row["95%"])
        p99 = to_float(row["99%"])
        endpoints[row["Name"]] = {
            "requests": int(row["Request Count"]),
            "failures": int(row["Failure Count"]),
            "median_ms": to_float(row["Median Response Time"]),
            "p95_ms": p95,
            "p99_ms": p99,
            "max_ms": to_float(row["Max Response Time"]),
            "rps": round(to_float(row["Requests/s"]), 2),
            "p95_ok": p95 <= CRITERIA["p95_ms_max"],
            "p99_ok": p99 <= CRITERIA["p99_ms_max"],
        }
    if aggregated is None:
        raise RuntimeError("Brak wiersza 'Aggregated' w pliku statystyk Locust.")
    total = int(aggregated["Request Count"])
    failures = int(aggregated["Failure Count"])
    error_rate = 100.0 * failures / total if total else 100.0
    throughput = to_float(aggregated["Requests/s"])
    cpu_max = max((sample["cpu_percent"] for sample in sampler.samples), default=float("nan"))
    memory_max = max((sample["memory_mb"] for sample in sampler.samples), default=float("nan"))
    criteria = {
        "p95_le_500ms_each_endpoint": all(endpoint["p95_ok"] for endpoint in endpoints.values()),
        "p99_le_1000ms_each_endpoint": all(endpoint["p99_ok"] for endpoint in endpoints.values()),
        "error_rate_le_1_percent": error_rate <= CRITERIA["error_rate_max_percent"],
        "throughput_ge_15_rps": throughput >= CRITERIA["throughput_min_rps"],
        "cpu_le_80_percent": bool(sampler.samples) and cpu_max <= CRITERIA["cpu_max_percent"],
        "memory_le_512_mb": bool(sampler.samples) and memory_max <= CRITERIA["memory_max_mb"],
    }
    return {
        "endpoints": endpoints,
        "aggregated": {"requests": total, "failures": failures, "error_rate_percent": round(error_rate, 3),
                       "throughput_rps": round(throughput, 2), "p95_ms": to_float(aggregated["95%"]),
                       "p99_ms": to_float(aggregated["99%"])},
        "resources": {"samples": len(sampler.samples), "cpu_max_percent": cpu_max,
                      "memory_max_mb": memory_max, "sampler_error": sampler.error},
        "criteria": criteria,
        "passed": all(criteria.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="NFT-02: test obciążeniowy REST API (Locust).")
    parser.add_argument("--users", type=int, default=25)
    parser.add_argument("--spawn-rate", type=float, default=5)
    parser.add_argument("--run-time", default="3m")
    parser.add_argument("--stats-interval", type=float, default=5.0, help="Okres próbkowania docker stats [s].")
    parser.add_argument("--container", default=SETTINGS.container_main)
    parser.add_argument("--keep-data", action="store_true")
    args = parser.parse_args()

    client = LubeLoggerClient(SETTINGS.api_url)
    health = client.wait_until_healthy()
    print(f"Krok 1: GET /health -> {health}")
    client.delete_vehicles_with_plate(LICENSE_PLATE)
    vehicle_id = create_vehicle_with_history(client, LICENSE_PLATE, GAS_RECORDS, 0, REMINDERS)
    print(f"Przygotowano pojazd {LICENSE_PLATE} (id={vehicle_id}): {GAS_RECORDS} tankowań, {REMINDERS} przypomnień.")

    csv_prefix = results_path("nft02")
    sampler = DockerStatsSampler(args.container, args.stats_interval, results_path("nft02_docker_stats.csv"))
    environment = dict(os.environ, NFT02_VEHICLE_ID=str(vehicle_id))
    command = [sys.executable, "-m", "locust", "-f", str(LOCUSTFILE), "--headless",
               "-u", str(args.users), "-r", str(args.spawn_rate), "-t", args.run_time,
               "--host", SETTINGS.api_url, "--csv", str(csv_prefix),
               "--html", str(results_path("nft02_report.html")), "--only-summary"]
    print("Krok 2: " + " ".join(command))
    started_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    sampler.start()
    try:
        completed = subprocess.run(command, env=environment, check=False)
    finally:
        sampler.stop()
        sampler.join(timeout=60)
        sampler.write_csv()
        if not args.keep_data:
            client.delete_vehicles_with_plate(LICENSE_PLATE)
    finished_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    rows = read_locust_stats(Path(f"{csv_prefix}_stats.csv"))
    summary = {
        "test_case": "NFT-02",
        "started_at": started_at,
        "finished_at": finished_at,
        "host": SETTINGS.api_url,
        "profile": {"users": args.users, "spawn_rate": args.spawn_rate, "run_time": args.run_time,
                    "wait_time_s": [0.5, 1.5],
                    "mix_percent": {"GET /api/vehicle/gasrecords": 60, "GET /api/vehicle/reminders": 25,
                                    "GET /api/vehicles": 10, "POST /api/vehicle/gasrecords/add": 5}},
        "locust_exit_code": completed.returncode,
        "criteria_thresholds": CRITERIA,
        **evaluate(rows, sampler),
    }
    path = write_json("nft02_summary.json", summary)
    print(json.dumps({key: summary[key] for key in ("aggregated", "resources", "criteria", "passed")},
                     indent=2, ensure_ascii=False))
    print(f"Zapisano: {path}")
    print("NFT-02: " + ("ZALICZONY" if summary["passed"] else "NIEZALICZONY"))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

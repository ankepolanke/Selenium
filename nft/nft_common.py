"""Funkcje wspólne testów niefunkcjonalnych NFT-01..NFT-04."""
from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from common.lubelogger_client import LubeLoggerClient  # noqa: E402
from common.settings import RESULTS_DIR, SETTINGS  # noqa: E402

NFT_RESULTS_DIR = RESULTS_DIR / "nft"


def results_path(file_name: str) -> Path:
    NFT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return NFT_RESULTS_DIR / file_name


def write_json(file_name: str, data: object) -> Path:
    path = results_path(file_name)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def app_today() -> datetime:
    return datetime.now(ZoneInfo(SETTINGS.timezone))


def percentile(values: Iterable[float], fraction: float) -> float:
    """Percentyl metodą interpolacji liniowej (jak numpy.percentile, metoda 'linear')."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Brak danych do obliczenia percentyla.")
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * weight


def describe(values: list[float]) -> dict[str, float]:
    return {
        "n": len(values),
        "median": round(statistics.median(values), 1),
        "p90": round(percentile(values, 0.90), 1),
        "min": round(min(values), 1),
        "max": round(max(values), 1),
    }


def create_vehicle_with_history(client: LubeLoggerClient, license_plate: str, gas_records: int,
                                service_records: int, reminders: int) -> int:
    """Pojazd z historią o zadanej objętości, tworzony przez REST API.

    Tankowania: co 3 dni wstecz od dziś, co 450 km, 32–40 l, pełne zbiorniki.
    Serwisy: co 7 dni wstecz, przebiegi rosnące. Przypomnienia: metryka Odometer, terminy co 500 km.
    """
    vehicle_id = client.add_vehicle(2018, "Skoda", "Octavia", license_plate)
    today = app_today().date()
    start_odometer = 50000
    for index in range(gas_records):
        day = today - timedelta(days=3 * (gas_records - index))
        fuel = 32 + (index % 9)
        client.add_gas_record(vehicle_id, day.isoformat(), start_odometer + 450 * index, fuel,
                              round(fuel * 6.25, 2), is_fill_to_full=True, missed_fuel_up=False,
                              notes=f"NFT dane testowe {index + 1}")
    for index in range(service_records):
        day = today - timedelta(days=7 * (service_records - index))
        client.add_service_record(vehicle_id, day.isoformat(), start_odometer + 900 * index,
                                  f"Serwis okresowy {index + 1}", 150 + 10 * (index % 5))
    last_odometer = start_odometer + 450 * max(gas_records - 1, 0)
    for index in range(reminders):
        client.add_reminder(vehicle_id, f"Przypomnienie {index + 1}", "Odometer",
                            due_odometer=last_odometer + 500 * (index + 1))
    return vehicle_id


def clear_browser_cache(driver) -> None:
    if hasattr(driver, "execute_cdp_cmd"):
        driver.execute_cdp_cmd("Network.clearBrowserCache", {})
        return
    # webdriver.Remote nie ma execute_cdp_cmd; Selenium Grid przekazuje endpoint goog/cdp do węzła Chromium
    driver.command_executor._commands.setdefault(
        "executeCdpCommand", ("POST", "/session/$sessionId/goog/cdp/execute"))
    driver.execute("executeCdpCommand", {"cmd": "Network.clearBrowserCache", "params": {}})

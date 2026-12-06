"""Warunki wstępne i sprzątanie przez REST API.

Kroki, w których przedmiotem testu jest samo API, idą przez RequestsLibrary (resources/api.resource),
żeby żądania i odpowiedzi trafiały do logu Robot Framework.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from robot.api import logger
from robot.api.deco import keyword, library

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from common.lubelogger_client import LubeLoggerClient  # noqa: E402
from common.settings import SETTINGS  # noqa: E402

_NUMBER_PATTERN = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


@library(scope="GLOBAL", auto_keywords=False)
class LubeLoggerLibrary:
    def __init__(self) -> None:
        self._main = LubeLoggerClient(SETTINGS.api_url)
        self._auth = LubeLoggerClient(SETTINGS.auth_api_url)

    @keyword("Main Instance Should Be Healthy")
    def main_instance_should_be_healthy(self) -> None:
        status = self._main.wait_until_healthy()
        logger.info(f"Stan instancji głównej: {status}")

    @keyword("Auth Instance Should Be Healthy")
    def auth_instance_should_be_healthy(self) -> None:
        status = self._auth.wait_until_healthy()
        logger.info(f"Stan instancji z uwierzytelnianiem: {status}")

    @keyword("Apply Baseline User Settings")
    def apply_baseline_user_settings(self) -> None:
        """Jednostki metryczne i zakładki Dashboard, Service Records, Fuel, Odometer, Reminder, Planner, Notes."""
        self._main.apply_baseline_settings()
        logger.info("Zastosowano ustawienia WW-2.")

    @keyword("Create Test Vehicle")
    def create_test_vehicle(self, license_plate: str, year: str = "2018", make: str = "Skoda",
                            model: str = "Octavia", fuel_type: str = "Gasoline") -> int:
        """Najpierw usuwa pojazdy z tym numerem pozostałe po przerwanym przebiegu."""
        removed = self._main.delete_vehicles_with_plate(license_plate)
        if removed:
            logger.info(f"Usunięto {removed} pozostałych pojazdów o numerze {license_plate}.")
        vehicle_id = self._main.add_vehicle(year, make, model, license_plate, fuel_type)
        logger.info(f"Utworzono pojazd {year} {make} {model} ({license_plate}), id={vehicle_id}.")
        return vehicle_id

    @keyword("Delete Vehicles With Plate")
    def delete_vehicles_with_plate(self, license_plate: str) -> int:
        removed = self._main.delete_vehicles_with_plate(license_plate)
        logger.info(f"Usunięto pojazdów o numerze {license_plate}: {removed}.")
        return removed

    @keyword("Get Vehicle Count")
    def get_vehicle_count(self) -> int:
        return len(self._main.list_vehicles())

    @keyword("Count Vehicles With Plate")
    def count_vehicles_with_plate(self, license_plate: str) -> int:
        return len(self._main.find_vehicle_ids_by_plate(license_plate))

    @keyword("Add Gas Record Via Api")
    def add_gas_record_via_api(self, vehicle_id: int, date_iso: str, odometer: str, fuel: str,
                               cost: str, is_fill_to_full: bool = True, missed_fuel_up: bool = False,
                               notes: str = "") -> int:
        return self._main.add_gas_record(vehicle_id, date_iso, odometer, fuel, cost,
                                         _as_bool(is_fill_to_full), _as_bool(missed_fuel_up), notes)

    @keyword("Add Odometer Record Via Api")
    def add_odometer_record_via_api(self, vehicle_id: int, odometer: str, date_iso: str = "") -> None:
        self._main.add_odometer_record(vehicle_id, date_iso or self.get_app_date(0, "iso"), odometer)

    @keyword("Add Reminder Via Api")
    def add_reminder_via_api(self, vehicle_id: int, description: str, metric: str,
                             due_date_iso: str = "", due_odometer: str = "") -> None:
        self._main.add_reminder(vehicle_id, description, metric,
                                due_date_iso=due_date_iso or None,
                                due_odometer=due_odometer or None)

    @keyword("Ensure Authentication Enabled On Auth Instance")
    def ensure_authentication_enabled_on_auth_instance(self) -> None:
        self._auth.ensure_auth_enabled(SETTINGS.root_user, SETTINGS.root_password)
        logger.info("Uwierzytelnianie na instancji lubelogger-auth jest włączone.")

    @keyword("Ensure Authentication Disabled On Auth Instance")
    def ensure_authentication_disabled_on_auth_instance(self) -> None:
        self._auth.ensure_auth_disabled(SETTINGS.root_user, SETTINGS.root_password)
        logger.info("Uwierzytelnianie na instancji lubelogger-auth jest wyłączone.")

    @keyword("Authentication Should Be Enabled On Auth Instance")
    def authentication_should_be_enabled_on_auth_instance(self) -> None:
        if not self._auth.auth_is_enabled():
            raise AssertionError("Anonimowe żądanie GET / nie jest przekierowywane na /Login.")

    @keyword("Get App Date")
    def get_app_date(self, offset_days: int = 0, date_format: str = "ui") -> str:
        """Data D+offset w strefie aplikacji (LL_TZ), nie hosta.

        ``date_format``: ``ui`` (LL_UI_DATE_FORMAT), ``iso`` albo dowolny wzorzec ``strftime``.
        """
        today = datetime.now(ZoneInfo(SETTINGS.timezone)).date()
        day = today + timedelta(days=int(offset_days))
        if date_format == "ui":
            return day.strftime(SETTINGS.ui_date_format)
        if date_format == "iso":
            return day.isoformat()
        return day.strftime(date_format)

    @keyword("Convert Ui Number")
    def convert_ui_number(self, text: str) -> float:
        """Zamienia tekst liczby z UI (np. ``¤275.300``, ``11,400``, ``7.30 l/100km``) na liczbę."""
        match = _NUMBER_PATTERN.search(text.replace(" ", " "))
        if match is None:
            raise AssertionError(f"Tekst '{text}' nie zawiera liczby.")
        return float(match.group(0).replace(",", ""))

    @keyword("Ui Number Should Be")
    def ui_number_should_be(self, text: str, expected: str, tolerance: str = "0.005") -> None:
        actual = self.convert_ui_number(text)
        if abs(actual - float(expected)) > float(tolerance):
            raise AssertionError(f"Wartość z UI '{text}' ({actual}) różni się od oczekiwanej {expected}.")

    @keyword("Ui Date Should Be App Date")
    def ui_date_should_be_app_date(self, text: str, offset_days: int = 0) -> None:
        """Porównuje daty, nie napisy, więc zera wiodące i białe znaki w UI nie wpływają na wynik."""
        expected = datetime.strptime(self.get_app_date(offset_days, "iso"), "%Y-%m-%d").date()
        actual = datetime.strptime(text.strip(), SETTINGS.ui_date_format).date()
        if actual != expected:
            raise AssertionError(f"Data w UI {text} != oczekiwana {expected.isoformat()}.")


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1", "yes", "t", "tak")

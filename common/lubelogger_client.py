"""Klient HTTP LubeLogger 1.7.5 do przygotowania danych i sprzątania (nie jest przedmiotem testu)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests

# WW-2: zakładki pojazdu, z których korzystają testy
VISIBLE_TABS = [
    "Dashboard",
    "ServiceRecord",
    "GasRecord",
    "OdometerRecord",
    "ReminderRecord",
    "PlanRecord",
    "NoteRecord",
]

# Domyślna kolejność zakładek LubeLogger 1.7.5 (UserConfig.TabOrder)
TAB_ORDER = [
    "Dashboard",
    "PlanRecord",
    "OdometerRecord",
    "ServiceRecord",
    "RepairRecord",
    "UpgradeRecord",
    "GasRecord",
    "SupplyRecord",
    "TaxRecord",
    "NoteRecord",
    "InspectionRecord",
    "EquipmentRecord",
    "ReminderRecord",
]

# Ustawienia użytkownika wymagane przez WW-2 (jednostki metryczne, format liczb jak w ustawieniach domyślnych)
BASELINE_USER_SETTINGS: dict[str, str] = {
    "UseDarkMode": "false",
    "UseSystemColorMode": "false",
    "EnableCsvImports": "true",
    "UseMPG": "false",
    "UseDescending": "false",
    "HideZero": "false",
    "AutomaticDecimalFormat": "false",
    "UseUKMPG": "false",
    "UseThreeDecimalGasCost": "true",
    "UseThreeDecimalGasConsumption": "true",
    "UseMarkDownOnSavedNotes": "false",
    "EnableAutoReminderRefresh": "false",
    "EnableAutoOdometerInsert": "false",
    "EnableAutoFillOdometer": "false",
    "EnableShopSupplies": "false",
    "EnablePersistentDialog": "false",
    "ShowCalendar": "false",
    "ShowVehicleThumbnail": "false",
    "ShowSearch": "false",
    "DisableAutoZoom": "false",
    "EnableExtraFieldColumns": "false",
    "HideSoldVehicles": "false",
    "PreferredGasUnit": "",
    "PreferredGasMileageUnit": "",
    "UserLanguage": "en_US",
    "UserTheme": "",
    "UseUnitForFuelCost": "false",
    "UseGridInMobile": "false",
    "EnableNotesColumnWrap": "false",
    "DefaultTab": "Dashboard",
}


class LubeLoggerError(RuntimeError):
    """Nieoczekiwana odpowiedź aplikacji podczas przygotowania danych."""


@dataclass
class ApiResult:
    status_code: int
    body: Any


class LubeLoggerClient:
    def __init__(self, base_url: str, username: str | None = None, password: str | None = None,
                 timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.timeout = timeout
        if username and password:
            self.session.auth = (username, password)

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _json(self, method: str, path: str, *, params: dict | None = None,
              json_body: Any = None, expected: tuple[int, ...] = (200,)) -> Any:
        response = self.session.request(method, self._url(path), params=params, json=json_body,
                                        timeout=self.timeout, allow_redirects=False)
        if response.status_code not in expected:
            raise LubeLoggerError(
                f"{method} {path} -> HTTP {response.status_code}: {response.text[:300]}")
        try:
            return response.json()
        except ValueError as error:
            raise LubeLoggerError(f"{method} {path} zwrócił treść, która nie jest JSON: "
                                  f"{response.text[:300]}") from error

    @staticmethod
    def _require_success(body: Any, action: str) -> dict:
        if not isinstance(body, dict) or body.get("success") is not True:
            raise LubeLoggerError(f"{action} nie powiodło się: {body}")
        return body

    def health(self) -> dict:
        response = self.session.get(self._url("/health"), timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def wait_until_healthy(self, timeout_s: float = 120.0) -> dict:
        deadline = time.monotonic() + timeout_s
        last_error = ""
        while time.monotonic() < deadline:
            try:
                status = self.health()
                if status.get("status") == "pass":
                    return status
                last_error = str(status)
            except requests.RequestException as error:
                last_error = str(error)
            time.sleep(2)
        raise LubeLoggerError(f"Aplikacja {self.base_url} nie zgłosiła stanu 'pass' w {timeout_s} s: "
                              f"{last_error}")

    def list_vehicles(self) -> list[dict]:
        return self._json("GET", "/api/vehicles")

    def add_vehicle(self, year: int | str, make: str, model: str, license_plate: str,
                    fuel_type: str = "Gasoline") -> int:
        body = self._json("POST", "/api/vehicles/add", json_body={
            "year": str(year),
            "make": make,
            "model": model,
            "identifier": "LicensePlate",
            "licensePlate": license_plate,
            "fuelType": fuel_type,
        })
        self._require_success(body, f"Dodanie pojazdu {license_plate}")
        return int(body["additionalData"]["vehicleId"])

    def delete_vehicle(self, vehicle_id: int | str) -> None:
        body = self._json("DELETE", "/api/vehicles/delete", params={"id": int(vehicle_id)})
        self._require_success(body, f"Usunięcie pojazdu {vehicle_id}")

    def find_vehicle_ids_by_plate(self, license_plate: str) -> list[int]:
        return [int(vehicle["id"]) for vehicle in self.list_vehicles()
                if (vehicle.get("licensePlate") or "") == license_plate]

    def delete_vehicles_with_plate(self, license_plate: str) -> int:
        vehicle_ids = self.find_vehicle_ids_by_plate(license_plate)
        for vehicle_id in vehicle_ids:
            self.delete_vehicle(vehicle_id)
        return len(vehicle_ids)

    def add_gas_record(self, vehicle_id: int | str, date_iso: str, odometer: int | str,
                       fuel_consumed: float | str, cost: float | str, is_fill_to_full: bool = True,
                       missed_fuel_up: bool = False, notes: str = "") -> int:
        body = self._json("POST", "/api/vehicle/gasrecords/add", params={"vehicleId": int(vehicle_id)},
                          json_body={
                              "date": date_iso,
                              "odometer": str(odometer),
                              "fuelConsumed": str(fuel_consumed),
                              "cost": str(cost),
                              "isFillToFull": "true" if is_fill_to_full else "false",
                              "missedFuelUp": "true" if missed_fuel_up else "false",
                              "notes": notes,
                          })
        self._require_success(body, "Dodanie tankowania")
        return int(body["additionalData"]["recordId"])

    def add_odometer_record(self, vehicle_id: int | str, date_iso: str, odometer: int | str,
                            notes: str = "") -> None:
        body = self._json("POST", "/api/vehicle/odometerrecords/add",
                          params={"vehicleId": int(vehicle_id)},
                          json_body={"date": date_iso, "odometer": str(odometer), "notes": notes})
        self._require_success(body, "Dodanie odczytu licznika")

    def add_service_record(self, vehicle_id: int | str, date_iso: str, odometer: int | str,
                           description: str, cost: float | str, notes: str = "") -> None:
        body = self._json("POST", "/api/vehicle/servicerecords/add",
                          params={"vehicleId": int(vehicle_id)},
                          json_body={"date": date_iso, "odometer": str(odometer),
                                     "description": description, "cost": str(cost), "notes": notes})
        self._require_success(body, "Dodanie rekordu serwisowego")

    def add_reminder(self, vehicle_id: int | str, description: str, metric: str,
                     due_date_iso: str | None = None, due_odometer: int | str | None = None,
                     notes: str = "") -> None:
        payload: dict[str, str] = {"description": description, "metric": metric, "notes": notes}
        if due_date_iso is not None:
            payload["dueDate"] = due_date_iso
        if due_odometer is not None:
            payload["dueOdometer"] = str(due_odometer)
        body = self._json("POST", "/api/vehicle/reminders/add", params={"vehicleId": int(vehicle_id)},
                          json_body=payload)
        self._require_success(body, f"Dodanie przypomnienia {description}")

    def list_gas_records(self, vehicle_id: int | str) -> list[dict]:
        return self._json("GET", "/api/vehicle/gasrecords", params={"vehicleId": int(vehicle_id)})

    def list_reminders(self, vehicle_id: int | str) -> list[dict]:
        return self._json("GET", "/api/vehicle/reminders", params={"vehicleId": int(vehicle_id)})

    def apply_baseline_settings(self) -> None:
        """Zapisuje ustawienia użytkownika wymagane przez WW-2 tym samym żądaniem, które wysyła UI."""
        form: list[tuple[str, str]] = list(BASELINE_USER_SETTINGS.items())
        form.extend(("VisibleTabs", tab) for tab in VISIBLE_TABS)
        form.extend(("TabOrder", tab) for tab in TAB_ORDER)
        response = self.session.post(self._url("/Home/WriteToSettings"), data=form,
                                     timeout=self.timeout, allow_redirects=False)
        if response.status_code != 200 or response.text.strip().lower() != "true":
            raise LubeLoggerError(f"Zapis ustawień nie powiódł się: HTTP {response.status_code} "
                                  f"{response.text[:200]}")
        settings_html = self.session.get(self._url("/Home/Settings"), timeout=self.timeout).text
        if 'id="useMPG" checked' in settings_html:
            raise LubeLoggerError("Po zapisie ustawień opcja MPG nadal jest włączona.")

    def auth_is_enabled(self) -> bool:
        """Uwierzytelnianie jest włączone, gdy anonimowe żądanie GET / jest przekierowywane na /Login."""
        anonymous = requests.get(self._url("/"), timeout=self.timeout, allow_redirects=False)
        location = anonymous.headers.get("Location", "")
        return anonymous.status_code in (301, 302) and "/Login" in location

    def _wait_for_auth_state(self, enabled: bool, timeout_s: float = 30.0) -> None:
        deadline = time.monotonic() + timeout_s
        stable_checks = 0
        while time.monotonic() < deadline:
            if self.auth_is_enabled() == enabled:
                stable_checks += 1
                if stable_checks >= 3:
                    return
            else:
                stable_checks = 0
            time.sleep(1)
        raise LubeLoggerError(f"Stan uwierzytelniania nie zmienił się na enabled={enabled} "
                              f"w ciągu {timeout_s} s.")

    def login_session(self, username: str, password: str) -> requests.Session:
        session = requests.Session()
        response = session.post(self._url("/Login/Login"),
                                data={"userName": username, "password": password, "isPersistent": "false"},
                                timeout=self.timeout, allow_redirects=False)
        body = response.json()
        if body.get("success") is not True:
            raise LubeLoggerError(f"Logowanie {username} nie powiodło się: {body}")
        return session

    def ensure_auth_enabled(self, username: str, password: str) -> None:
        if self.auth_is_enabled():
            return
        response = requests.post(self._url("/Login/CreateLoginCreds"),
                                 data={"userName": username, "password": password},
                                 timeout=self.timeout, allow_redirects=False)
        if response.status_code != 200 or response.text.strip().lower() != "true":
            raise LubeLoggerError(f"Włączenie uwierzytelniania nie powiodło się: HTTP "
                                  f"{response.status_code} {response.text[:200]}")
        self._wait_for_auth_state(True)

    def ensure_auth_disabled(self, username: str, password: str) -> None:
        if not self.auth_is_enabled():
            return
        session = self.login_session(username, password)
        response = session.post(self._url("/Login/DestroyLoginCreds"), timeout=self.timeout,
                                allow_redirects=False)
        if response.status_code != 200 or response.text.strip().lower() != "true":
            raise LubeLoggerError(f"Wyłączenie uwierzytelniania nie powiodło się: HTTP "
                                  f"{response.status_code} {response.text[:200]}")
        self._wait_for_auth_state(False)

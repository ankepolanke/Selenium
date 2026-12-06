"""NFT-02: profil obciążenia REST API LubeLogger dla Locust.

Profil (zgodny z przypadkiem NFT-02): 60% GET /api/vehicle/gasrecords, 25% GET /api/vehicle/reminders,
10% GET /api/vehicles, 5% POST /api/vehicle/gasrecords/add; czas namysłu 0,5–1,5 s.
Identyfikator pojazdu przekazuje zmienna środowiskowa NFT02_VEHICLE_ID (ustawia ją nft02_load_test.py).
Za błąd uznaje się HTTP >= 400, odpowiedź niebędącą poprawnym JSON lub ``success: false``.
"""
from __future__ import annotations

import itertools
import os
from datetime import date

from locust import HttpUser, between, task

VEHICLE_ID = int(os.environ.get("NFT02_VEHICLE_ID", "0"))
START_ODOMETER = int(os.environ.get("NFT02_START_ODOMETER", "200000"))
_odometer_sequence = itertools.count(START_ODOMETER, 10)


class LubeLoggerApiUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self) -> None:
        if VEHICLE_ID <= 0:
            raise RuntimeError("Ustaw NFT02_VEHICLE_ID (uruchom test przez nft/nft02_load_test.py).")

    def _get_json_list(self, path: str, name: str) -> None:
        params = {"vehicleId": VEHICLE_ID} if "vehicle/" in path else None
        with self.client.get(path, params=params, name=name, catch_response=True) as response:
            if response.status_code >= 400:
                response.failure(f"HTTP {response.status_code}")
                return
            try:
                body = response.json()
            except ValueError:
                response.failure("Odpowiedź nie jest JSON")
                return
            if not isinstance(body, list):
                response.failure(f"Oczekiwano listy JSON, otrzymano {type(body).__name__}")
                return
            response.success()

    @task(60)
    def get_gas_records(self) -> None:
        self._get_json_list("/api/vehicle/gasrecords", "GET /api/vehicle/gasrecords")

    @task(25)
    def get_reminders(self) -> None:
        self._get_json_list("/api/vehicle/reminders", "GET /api/vehicle/reminders")

    @task(10)
    def get_vehicles(self) -> None:
        self._get_json_list("/api/vehicles", "GET /api/vehicles")

    @task(5)
    def add_gas_record(self) -> None:
        payload = {
            "date": date.today().isoformat(),
            "odometer": str(next(_odometer_sequence)),
            "fuelConsumed": "35",
            "cost": "220",
            "isFillToFull": "true",
            "missedFuelUp": "false",
            "notes": "NFT-02 Locust",
        }
        with self.client.post("/api/vehicle/gasrecords/add", params={"vehicleId": VEHICLE_ID}, json=payload,
                              name="POST /api/vehicle/gasrecords/add", catch_response=True) as response:
            if response.status_code >= 400:
                response.failure(f"HTTP {response.status_code}")
                return
            try:
                body = response.json()
            except ValueError:
                response.failure("Odpowiedź nie jest JSON")
                return
            if body.get("success") is not True:
                response.failure(f"success=false: {body.get('message')}")
                return
            response.success()

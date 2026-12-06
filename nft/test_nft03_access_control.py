"""NFT-03: kontrola dostępu do API i widoków po włączeniu uwierzytelniania (instancja lubelogger-auth).

Tablica decyzyjna: rodzaj poświadczeń × kanał dostępu, reguły R1–R6. ISO/IEC 25010:2023: zabezpieczenia.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

from nft_common import SETTINGS, LubeLoggerClient  # noqa: E402

LICENSE_PLATE = "DW NFT03"
TIMEOUT = 30


@pytest.fixture(scope="module")
def auth_instance():
    """Warunki wstępne: uwierzytelnianie włączone, konto root, co najmniej jeden pojazd o znanym id."""
    anonymous = LubeLoggerClient(SETTINGS.auth_api_url)
    anonymous.wait_until_healthy()
    anonymous.ensure_auth_enabled(SETTINGS.root_user, SETTINGS.root_password)
    root = LubeLoggerClient(SETTINGS.auth_api_url, SETTINGS.root_user, SETTINGS.root_password)
    root.delete_vehicles_with_plate(LICENSE_PLATE)
    vehicle_id = root.add_vehicle(2018, "Skoda", "Octavia", LICENSE_PLATE)
    yield {"vehicle_id": vehicle_id}
    root.delete_vehicles_with_plate(LICENSE_PLATE)


def api_url(path: str) -> str:
    return f"{SETTINGS.auth_api_url}{path}"


def test_r1_api_without_credentials_returns_401_with_basic_challenge(auth_instance):
    response = requests.get(api_url("/api/vehicles"), timeout=TIMEOUT, allow_redirects=False)
    assert response.status_code == 401
    assert "basic" in response.headers.get("WWW-Authenticate", "").lower()
    assert LICENSE_PLATE not in response.text


def test_r2_api_with_wrong_password_returns_401(auth_instance):
    response = requests.get(api_url("/api/vehicles"), auth=(SETTINGS.root_user, "wrong-pass"),
                            timeout=TIMEOUT, allow_redirects=False)
    assert response.status_code == 401
    assert LICENSE_PLATE not in response.text


def test_r3_api_with_valid_credentials_returns_vehicle_list(auth_instance):
    response = requests.get(api_url("/api/vehicles"), auth=(SETTINGS.root_user, SETTINGS.root_password),
                            timeout=TIMEOUT, allow_redirects=False)
    assert response.status_code == 200
    assert response.headers.get("Content-Type", "").startswith("application/json")
    vehicles = response.json()
    assert isinstance(vehicles, list)
    assert any(vehicle.get("licensePlate") == LICENSE_PLATE for vehicle in vehicles)


def test_r4_ui_root_without_session_redirects_to_login(auth_instance):
    response = requests.get(api_url("/"), timeout=TIMEOUT, allow_redirects=False)
    assert response.status_code == 302
    assert "/Login/Index" in response.headers.get("Location", "")


def test_r5_ui_vehicle_view_without_session_redirects_with_return_url(auth_instance):
    vehicle_id = auth_instance["vehicle_id"]
    response = requests.get(api_url(f"/Vehicle/Index?vehicleId={vehicle_id}"), timeout=TIMEOUT,
                            allow_redirects=False)
    assert response.status_code == 302
    location = response.headers.get("Location", "")
    assert "/Login/Index" in location
    assert "redirectURLBase64=" in location
    assert LICENSE_PLATE not in response.text


def test_r6_ui_vehicle_view_with_session_cookie_returns_200(auth_instance):
    vehicle_id = auth_instance["vehicle_id"]
    session = requests.Session()
    login = session.post(api_url("/Login/Login"),
                         data={"userName": SETTINGS.root_user, "password": SETTINGS.root_password,
                               "isPersistent": "false"},
                         timeout=TIMEOUT, allow_redirects=False)
    assert login.status_code == 200
    assert login.json().get("success") is True
    assert session.cookies, "Logowanie nie ustawiło ciasteczka sesji."
    try:
        response = session.get(api_url(f"/Vehicle/Index?vehicleId={vehicle_id}"), timeout=TIMEOUT,
                               allow_redirects=False)
        assert response.status_code == 200
        assert LICENSE_PLATE in response.text
    finally:
        session.post(api_url("/Login/LogOut"), timeout=TIMEOUT, allow_redirects=False)

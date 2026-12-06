"""NFT-01: czas ładowania kluczowych widoków UI (W3C Navigation Timing Level 2).

ISO/IEC 25010:2023: wydajność, zachowanie w czasie. Kod wyjścia 1 oznacza niespełnione kryterium.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from nft_common import (SETTINGS, LubeLoggerClient, clear_browser_cache, create_vehicle_with_history,
                        describe, results_path, write_json)
from common.settings import create_webdriver

LICENSE_PLATE = "DW NFT01"
GAS_RECORDS = 100
SERVICE_RECORDS = 50
REMINDERS = 30
CRITERIA_MS = {
    "median_dom_content_loaded": 1000,
    "median_load": 2000,
    "p90_load": 3000,
    "median_fuel_tab": 1000,
}

NAVIGATION_ENTRY_JS = """
const entries = performance.getEntriesByType('navigation');
if (!entries.length) { return null; }
return entries[0].toJSON();
"""

# Mierzy czas od kliknięcia zakładki „Fuel” do wyświetlenia w tabeli oczekiwanej liczby wierszy.
FUEL_TAB_CLICK_JS = """
const expectedRows = arguments[0];
const done = arguments[arguments.length - 1];
const tab = document.querySelector('#vehicleTab > li > button#gas-tab');
if (!tab) { done({error: 'Brak zakładki Fuel'}); return; }
const started = performance.now();
const deadline = started + 30000;
function check() {
    const rows = document.querySelectorAll('#gas-tab-pane tbody tr[data-rowid]').length;
    if (rows >= expectedRows) { done({elapsed: performance.now() - started, rows: rows}); return; }
    if (performance.now() > deadline) { done({error: 'Przekroczono 30 s', rows: rows}); return; }
    requestAnimationFrame(check);
}
tab.click();
requestAnimationFrame(check);
"""


def wait_for_load_event(driver) -> dict:
    WebDriverWait(driver, 30).until(lambda d: d.execute_script("return document.readyState") == "complete")
    WebDriverWait(driver, 30).until(
        lambda d: (d.execute_script(NAVIGATION_ENTRY_JS) or {}).get("loadEventEnd", 0) > 0)
    return driver.execute_script(NAVIGATION_ENTRY_JS)


def measure_navigation(driver, url: str) -> dict[str, float]:
    clear_browser_cache(driver)
    driver.get("about:blank")
    driver.get(url)
    entry = wait_for_load_event(driver)
    return {
        "ttfb": entry["responseStart"] - entry["requestStart"],
        "dom_content_loaded": entry["domContentLoadedEventEnd"] - entry["startTime"],
        "load": entry["loadEventEnd"] - entry["startTime"],
    }


def measure_fuel_tab(driver, vehicle_url: str) -> float:
    clear_browser_cache(driver)
    driver.get(vehicle_url)
    wait_for_load_event(driver)
    WebDriverWait(driver, 30).until(
        ec.element_to_be_clickable((By.CSS_SELECTOR, "#vehicleTab > li > button#gas-tab")))
    WebDriverWait(driver, 30).until(lambda d: d.execute_script("return window.jQuery && jQuery.active === 0"))
    driver.set_script_timeout(40)
    result = driver.execute_async_script(FUEL_TAB_CLICK_JS, GAS_RECORDS)
    if "error" in result:
        raise RuntimeError(f"Pomiar zakładki Fuel nie powiódł się: {result}")
    return float(result["elapsed"])


def evaluate_view(samples: list[dict[str, float]]) -> dict:
    ttfb = describe([sample["ttfb"] for sample in samples])
    dcl = describe([sample["dom_content_loaded"] for sample in samples])
    load = describe([sample["load"] for sample in samples])
    criteria = {
        "median_dom_content_loaded_le_1000ms": dcl["median"] <= CRITERIA_MS["median_dom_content_loaded"],
        "median_load_le_2000ms": load["median"] <= CRITERIA_MS["median_load"],
        "p90_load_le_3000ms": load["p90"] <= CRITERIA_MS["p90_load"],
    }
    return {"ttfb_ms": ttfb, "dom_content_loaded_ms": dcl, "load_ms": load, "criteria": criteria,
            "passed": all(criteria.values()),
            "samples_ms": [{key: round(value, 1) for key, value in sample.items()} for sample in samples]}


def main() -> int:
    parser = argparse.ArgumentParser(description="NFT-01: pomiar Navigation Timing kluczowych widoków.")
    parser.add_argument("--runs", type=int, default=10, help="Liczba pomiarów na widok (domyślnie 10).")
    parser.add_argument("--keep-data", action="store_true", help="Nie usuwaj pojazdu testowego po pomiarach.")
    args = parser.parse_args()

    client = LubeLoggerClient(SETTINGS.api_url)
    client.wait_until_healthy()
    client.apply_baseline_settings()
    client.delete_vehicles_with_plate(LICENSE_PLATE)
    print(f"Przygotowanie danych: pojazd {LICENSE_PLATE}, {GAS_RECORDS} tankowań, "
          f"{SERVICE_RECORDS} serwisów, {REMINDERS} przypomnień...")
    vehicle_id = create_vehicle_with_history(client, LICENSE_PLATE, GAS_RECORDS, SERVICE_RECORDS, REMINDERS)

    views = {
        "Garage (/Home)": f"{SETTINGS.base_url}/Home",
        f"Widok pojazdu {LICENSE_PLATE} (/Vehicle/Index)": f"{SETTINGS.base_url}/Vehicle/Index?vehicleId={vehicle_id}",
        "Settings (/Home/Index?tab=settings)": f"{SETTINGS.base_url}/Home/Index?tab=settings",
    }
    vehicle_url = f"{SETTINGS.base_url}/Vehicle/Index?vehicleId={vehicle_id}&tab=report"
    report: dict = {
        "test_case": "NFT-01",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "base_url": SETTINGS.base_url,
        "runs_per_view": args.runs,
        "warmup_runs": 1,
        "criteria_ms": CRITERIA_MS,
        "browser_window": f"{SETTINGS.window_width}x{SETTINGS.window_height}",
        "views": {},
    }
    driver = create_webdriver()
    try:
        report["browser_version"] = driver.capabilities.get("browserVersion", "")
        for view_name, url in views.items():
            measure_navigation(driver, url)  # rozgrzewka, wynik odrzucany
            samples = [measure_navigation(driver, url) for _ in range(args.runs)]
            report["views"][view_name] = {"url": url, **evaluate_view(samples)}
            print(f"{view_name}: {report['views'][view_name]['load_ms']}")
        measure_fuel_tab(driver, vehicle_url)  # rozgrzewka, wynik odrzucany
        fuel_samples = [measure_fuel_tab(driver, vehicle_url) for _ in range(args.runs)]
        fuel_stats = describe(fuel_samples)
        report["fuel_tab_click_to_table"] = {
            "rows_expected": GAS_RECORDS,
            "elapsed_ms": fuel_stats,
            "criteria": {"median_le_1000ms": fuel_stats["median"] <= CRITERIA_MS["median_fuel_tab"]},
            "samples_ms": [round(value, 1) for value in fuel_samples],
        }
        report["fuel_tab_click_to_table"]["passed"] = all(
            report["fuel_tab_click_to_table"]["criteria"].values())
        print(f"Zakładka Fuel (klik → tabela): {fuel_stats}")
    finally:
        driver.quit()
        if not args.keep_data:
            client.delete_vehicles_with_plate(LICENSE_PLATE)

    report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    report["passed"] = all(view["passed"] for view in report["views"].values()) and \
        report["fuel_tab_click_to_table"]["passed"]
    json_path = write_json("nft01_navigation_timing.json", report)

    csv_path = results_path("nft01_navigation_timing.csv")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["widok", "metryka", "n", "mediana_ms", "p90_ms", "min_ms", "max_ms"])
        for view_name, view in report["views"].items():
            for metric in ("ttfb_ms", "dom_content_loaded_ms", "load_ms"):
                stats = view[metric]
                writer.writerow([view_name, metric, stats["n"], stats["median"], stats["p90"], stats["min"],
                                 stats["max"]])
        stats = report["fuel_tab_click_to_table"]["elapsed_ms"]
        writer.writerow(["Zakładka Fuel (klik → tabela 100 wierszy)", "elapsed_ms", stats["n"], stats["median"],
                         stats["p90"], stats["min"], stats["max"]])
    print(f"Zapisano: {json_path} oraz {csv_path}")
    print("NFT-01: " + ("ZALICZONY" if report["passed"] else "NIEZALICZONY"))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

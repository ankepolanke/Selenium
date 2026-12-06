"""NFT-04: dostępność kluczowych widoków wg WCAG 2.1 A/AA (axe-core + Selenium).

Lista kontrolna: reguły axe z tagami wcag2a, wcag2aa, wcag21a, wcag21aa. Kod wyjścia 1 oznacza naruszenia
critical/serious w co najmniej jednym widoku.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections import Counter
from datetime import timedelta

from axe_selenium_python import Axe
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from nft_common import SETTINGS, LubeLoggerClient, app_today, results_path, write_json
from common.settings import create_webdriver, wait_until_modal_open

LICENSE_PLATE = "DW NFT04"
WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]
BLOCKING_IMPACTS = ("critical", "serious")
AXE_OPTIONS = json.dumps({"runOnly": {"type": "tag", "values": WCAG_TAGS}, "resultTypes": ["violations"]})


def wcag_criteria(tags: list[str]) -> list[str]:
    """Zamienia tagi axe (np. 'wcag143') na numery kryteriów sukcesu WCAG (np. '1.4.3')."""
    criteria = []
    for tag in tags:
        match = re.fullmatch(r"wcag(\d)(\d)(\d+)", tag)
        if match:
            criteria.append(".".join(match.groups()))
    return criteria


def wait_for_ajax(driver) -> None:
    WebDriverWait(driver, 30).until(lambda d: d.execute_script(
        "return document.readyState === 'complete' && (!window.jQuery || jQuery.active === 0)"))


def analyse(driver, view_name: str, context: str | None) -> dict:
    axe = Axe(driver)
    axe.inject()
    driver.set_script_timeout(120)
    results = axe.run(context=context, options=AXE_OPTIONS)
    violations = []
    for violation in results["violations"]:
        violations.append({
            "rule": violation["id"],
            "impact": violation.get("impact") or "unknown",
            "nodes": len(violation["nodes"]),
            "wcag_criteria": wcag_criteria(violation["tags"]),
            "tags": violation["tags"],
            "help": violation["help"],
            "help_url": violation["helpUrl"],
            "targets": [", ".join(node["target"]) if isinstance(node["target"], list) else str(node["target"])
                        for node in violation["nodes"]][:20],
        })
    impacts = Counter(violation["impact"] for violation in violations)
    blocking = sum(impacts.get(impact, 0) for impact in BLOCKING_IMPACTS)
    return {
        "view": view_name,
        "url": driver.current_url,
        "context": context or "document",
        "axe_version": results.get("testEngine", {}).get("version", ""),
        "violations_by_impact": dict(impacts),
        "blocking_violations": blocking,
        "passed": blocking == 0,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="NFT-04: analiza dostępności WCAG 2.1 A/AA (axe-core).")
    parser.add_argument("--keep-data", action="store_true")
    args = parser.parse_args()

    main_client = LubeLoggerClient(SETTINGS.api_url)
    main_client.wait_until_healthy()
    main_client.apply_baseline_settings()
    main_client.delete_vehicles_with_plate(LICENSE_PLATE)
    vehicle_id = main_client.add_vehicle(2018, "Skoda", "Octavia", LICENSE_PLATE)
    today = app_today().date()
    for index in range(5):
        day = today - timedelta(days=10 * (5 - index))
        main_client.add_gas_record(vehicle_id, day.isoformat(), 20000 + 500 * index, 35 + index, 220 + 5 * index)

    auth_client = LubeLoggerClient(SETTINGS.auth_api_url)
    auth_client.wait_until_healthy()
    auth_client.ensure_auth_enabled(SETTINGS.root_user, SETTINGS.root_password)

    report = {"test_case": "NFT-04", "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "wcag_tags": WCAG_TAGS, "blocking_impacts": list(BLOCKING_IMPACTS), "views": []}
    driver = create_webdriver()
    try:
        report["browser_version"] = driver.capabilities.get("browserVersion", "")
        driver.get(f"{SETTINGS.auth_base_url}/Login")
        WebDriverWait(driver, 30).until(ec.visibility_of_element_located((By.ID, "inputUserName")))
        wait_for_ajax(driver)
        report["views"].append(analyse(driver, "Login", None))
        driver.get(f"{SETTINGS.base_url}/Home")
        WebDriverWait(driver, 30).until(ec.visibility_of_element_located(
            (By.CSS_SELECTOR, "#garageContainer .garage-item-add .card")))
        wait_for_ajax(driver)
        report["views"].append(analyse(driver, "Garage", None))
        driver.find_element(By.CSS_SELECTOR, "#garageContainer .garage-item-add .card").click()
        wait_until_modal_open(driver, "addVehicleModal")
        wait_for_ajax(driver)
        report["views"].append(analyse(driver, "Add New Vehicle (modal)", "#addVehicleModal"))
        driver.get(f"{SETTINGS.base_url}/Vehicle/Index?vehicleId={vehicle_id}&tab=gas")
        WebDriverWait(driver, 30).until(ec.presence_of_element_located(
            (By.CSS_SELECTOR, "#gas-tab-pane tbody tr[data-rowid]")))
        wait_for_ajax(driver)
        report["views"].append(analyse(driver, "Vehicle – Fuel tab", None))
    finally:
        driver.quit()
        if not args.keep_data:
            main_client.delete_vehicles_with_plate(LICENSE_PLATE)

    report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    report["passed"] = all(view["passed"] for view in report["views"])
    json_path = write_json("nft04_accessibility.json", report)
    csv_path = results_path("nft04_accessibility_summary.csv")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["widok", "regula", "wplyw", "liczba_wezlow", "kryteria_wcag", "opis"])
        for view in report["views"]:
            if not view["violations"]:
                writer.writerow([view["view"], "-", "-", 0, "-", "brak naruszeń"])
            for violation in view["violations"]:
                writer.writerow([view["view"], violation["rule"], violation["impact"], violation["nodes"],
                                 " ".join(violation["wcag_criteria"]), violation["help"]])
    for view in report["views"]:
        print(f"{view['view']}: {view['violations_by_impact'] or 'brak naruszeń'} -> "
              f"{'OK' if view['passed'] else 'naruszenia critical/serious'}")
    print(f"Zapisano: {json_path} oraz {csv_path}")
    print("NFT-04: " + ("ZALICZONY" if report["passed"] else "NIEZALICZONY"))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

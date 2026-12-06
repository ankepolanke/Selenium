"""Zrzut ekranu i uproszczony DOM widoków ocenianych przez LLM-as-a-Judge.

Widoki: login (instancja lubelogger-auth), garage, add_vehicle_modal, fuel_tab.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from common.lubelogger_client import LubeLoggerClient  # noqa: E402
from common.settings import RESULTS_DIR, SETTINGS, create_webdriver, wait_until_modal_open  # noqa: E402

CAPTURES_DIR = RESULTS_DIR / "judge" / "captures"
LICENSE_PLATE = "DW JUDGE"
MAX_OUTLINE_LINES = 400

VIEWS = {
    "login": {
        "name": "Strona logowania",
        "purpose": "Uwierzytelnienie użytkownika (nazwa użytkownika, hasło, zapamiętanie logowania) przed dostępem "
                   "do danych pojazdów.",
        "scope": None,
    },
    "garage": {
        "name": "Garaż (lista pojazdów)",
        "purpose": "Przegląd wszystkich pojazdów użytkownika, przejście do szczegółów pojazdu i dodanie nowego pojazdu.",
        "scope": None,
    },
    "add_vehicle_modal": {
        "name": "Formularz „Add New Vehicle”",
        "purpose": "Wprowadzenie danych nowego pojazdu (rok, marka, model, numer rejestracyjny, rodzaj paliwa, "
                   "opcjonalne informacje o zakupie i sprzedaży) z walidacją pól obowiązkowych.",
        "scope": "#addVehicleModal",
    },
    "fuel_tab": {
        "name": "Zakładka „Fuel” pojazdu",
        "purpose": "Rejestr tankowań pojazdu: tabela rekordów, zużycie paliwa, koszty, statystyki zbiorcze "
                   "i dodawanie nowego tankowania.",
        "scope": "#gas-tab-pane",
    },
}

# Uproszczony DOM: tylko widoczne elementy istotne dla oceny użyteczności i dostępności.
DOM_OUTLINE_JS = r"""
const root = arguments[0] ? document.querySelector(arguments[0]) : document.body;
const maxLines = arguments[1];
const lines = [];
function visible(el) {
  const style = window.getComputedStyle(el);
  if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return false;
  const rect = el.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}
function clean(text) { return (text || '').replace(/\s+/g, ' ').trim().slice(0, 160); }
function labelFor(el) {
  if (el.getAttribute('aria-label')) return clean(el.getAttribute('aria-label'));
  if (el.id) {
    const label = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
    if (label) return clean(label.innerText);
  }
  const parentLabel = el.closest('label');
  return parentLabel ? clean(parentLabel.innerText) : '';
}
function describe(el) {
  const tag = el.tagName.toLowerCase();
  if (/^h[1-6]$/.test(tag) || el.classList.contains('modal-title')) return 'NAGŁÓWEK ' + tag + ': ' + clean(el.innerText);
  if (tag === 'button' || el.getAttribute('role') === 'button') {
    const name = clean(el.innerText) || clean(el.getAttribute('aria-label')) || clean(el.getAttribute('title'));
    return 'PRZYCISK: "' + name + '"' + (name ? '' : ' [brak dostępnej nazwy]') + (el.disabled ? ' [wyłączony]' : '');
  }
  if (tag === 'a' && el.getAttribute('href') !== null) return 'ŁĄCZE: "' + clean(el.innerText || el.getAttribute('aria-label')) + '"';
  if (tag === 'input' || tag === 'textarea' || tag === 'select') {
    const type = tag === 'input' ? (el.getAttribute('type') || 'text') : tag;
    if (type === 'hidden') return null;
    let value = '';
    if (tag === 'select') { value = el.selectedOptions.length ? clean(el.selectedOptions[0].innerText) : ''; }
    else if (type === 'checkbox' || type === 'radio') { value = el.checked ? 'zaznaczone' : 'niezaznaczone'; }
    else { value = clean(el.value); }
    const invalid = el.classList.contains('is-invalid') ? ' [is-invalid]' : '';
    return 'POLE ' + type + ': etykieta="' + labelFor(el) + '" placeholder="' + clean(el.getAttribute('placeholder')) +
           '" wartość="' + value + '"' + (el.required ? ' [required]' : '') + invalid;
  }
  if (tag === 'img') return 'OBRAZ: alt=' + (el.hasAttribute('alt') ? '"' + clean(el.getAttribute('alt')) + '"' : '[brak atrybutu alt]');
  if (tag === 'th') return 'NAGŁÓWEK KOLUMNY: ' + clean(el.innerText);
  if (el.classList.contains('badge')) return 'ODZNAKA: ' + clean(el.innerText);
  if (el.classList.contains('card-body')) return 'KARTA: ' + clean(el.innerText);
  if (tag === 'label') return null;
  return null;
}
const selector = 'h1,h2,h3,h4,h5,h6,.modal-title,button,[role=button],a[href],input,textarea,select,img,th,.badge,.card-body';
for (const el of root.querySelectorAll(selector)) {
  if (lines.length >= maxLines) { lines.push('… (obcięto do ' + maxLines + ' linii)'); break; }
  if (!visible(el)) continue;
  const line = describe(el);
  if (line) lines.push(line);
}
const rows = root.querySelectorAll('tbody tr');
const sampleRows = [];
for (const row of Array.from(rows).slice(0, 5)) {
  if (visible(row)) sampleRows.push('WIERSZ TABELI: ' + Array.from(row.querySelectorAll('td'))
      .filter(visible).map(td => clean(td.innerText)).join(' | '));
}
return {
  title: document.title,
  lang: document.documentElement.getAttribute('lang') || '',
  url: window.location.href,
  viewport: window.innerWidth + 'x' + window.innerHeight,
  outline: lines.concat(sampleRows),
  table_rows_total: rows.length
};
"""


def wait_for_page(driver) -> None:
    WebDriverWait(driver, 30).until(lambda d: d.execute_script(
        "return document.readyState === 'complete' && (!window.jQuery || jQuery.active === 0)"))
    time.sleep(0.5)  # animacje Bootstrap (modal, zakładki)


def prepare_data() -> int:
    """Pojazd z kilkoma tankowaniami, aby zakładka „Fuel” i garaż zawierały realistyczne dane."""
    main_client = LubeLoggerClient(SETTINGS.api_url)
    main_client.wait_until_healthy()
    main_client.apply_baseline_settings()
    main_client.delete_vehicles_with_plate(LICENSE_PLATE)
    vehicle_id = main_client.add_vehicle(2018, "Skoda", "Octavia", LICENSE_PLATE)
    today = datetime.now(ZoneInfo(SETTINGS.timezone)).date()
    for index in range(8):
        day = today - timedelta(days=14 * (8 - index))
        fuel = 34 + index % 4
        main_client.add_gas_record(vehicle_id, day.isoformat(), 30000 + 560 * index, fuel, round(fuel * 6.4, 2),
                                   is_fill_to_full=index != 3, missed_fuel_up=False)
    auth_client = LubeLoggerClient(SETTINGS.auth_api_url)
    auth_client.wait_until_healthy()
    auth_client.ensure_auth_enabled(SETTINGS.root_user, SETTINGS.root_password)
    return vehicle_id


def open_view(driver, view_id: str, vehicle_id: int) -> None:
    if view_id == "login":
        driver.get(f"{SETTINGS.auth_base_url}/Login")
        WebDriverWait(driver, 30).until(ec.visibility_of_element_located((By.ID, "inputUserName")))
    elif view_id == "garage":
        driver.get(f"{SETTINGS.base_url}/Home")
        WebDriverWait(driver, 30).until(ec.visibility_of_element_located(
            (By.CSS_SELECTOR, "#garageContainer .garage-item-add .card")))
    elif view_id == "add_vehicle_modal":
        driver.get(f"{SETTINGS.base_url}/Home")
        tile = WebDriverWait(driver, 30).until(ec.element_to_be_clickable(
            (By.CSS_SELECTOR, "#garageContainer .garage-item-add .card")))
        tile.click()
        wait_until_modal_open(driver, "addVehicleModal")
    elif view_id == "fuel_tab":
        driver.get(f"{SETTINGS.base_url}/Vehicle/Index?vehicleId={vehicle_id}&tab=gas")
        WebDriverWait(driver, 30).until(ec.presence_of_element_located(
            (By.CSS_SELECTOR, "#gas-tab-pane tbody tr[data-rowid]")))
    else:
        raise ValueError(f"Nieznany widok: {view_id}")
    wait_for_page(driver)


def capture_view(driver, view_id: str, vehicle_id: int) -> Path:
    view = VIEWS[view_id]
    open_view(driver, view_id, vehicle_id)
    target = CAPTURES_DIR / view_id
    target.mkdir(parents=True, exist_ok=True)
    driver.save_screenshot(str(target / "screenshot.png"))
    dom = driver.execute_script(DOM_OUTLINE_JS, view["scope"], MAX_OUTLINE_LINES)
    outline = "\n".join(dom["outline"])
    (target / "dom_outline.txt").write_text(outline + "\n", encoding="utf-8")
    meta = {
        "view_id": view_id,
        "view_name": view["name"],
        "purpose": view["purpose"],
        "scope": view["scope"] or "document",
        "url": dom["url"],
        "title": dom["title"],
        "lang": dom["lang"],
        "viewport": dom["viewport"],
        "table_rows_total": dom["table_rows_total"],
        "captured_at": datetime.now(ZoneInfo(SETTINGS.timezone)).isoformat(timespec="seconds"),
        "browser_version": driver.capabilities.get("browserVersion", ""),
    }
    (target / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Przechwycenie widoków LubeLogger dla LLM-as-a-Judge.")
    parser.add_argument("--views", nargs="+", default=list(VIEWS), choices=list(VIEWS))
    parser.add_argument("--keep-data", action="store_true", help="Nie usuwaj pojazdu DW JUDGE po przechwyceniu.")
    args = parser.parse_args()

    vehicle_id = prepare_data()
    driver = create_webdriver()
    try:
        for view_id in args.views:
            path = capture_view(driver, view_id, vehicle_id)
            print(f"{view_id}: zapisano {path}")
    finally:
        driver.quit()
        if not args.keep_data:
            LubeLoggerClient(SETTINGS.api_url).delete_vehicles_with_plate(LICENSE_PLATE)
    return 0


if __name__ == "__main__":
    sys.exit(main())

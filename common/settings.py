"""Konfiguracja wspólna dla RF, NFT i LLM-as-a-Judge: zmienne LL_* ze środowiska, uzupełniane z pliku .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env", override=False)
except ImportError:
    pass


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


# run.py --output-dir ustawia LL_RESULTS_DIR, żeby podprocesy (robot, NFT, judge) pisały do jednego katalogu.
RESULTS_DIR = Path(_env("LL_RESULTS_DIR", str(PROJECT_ROOT / "results"))).expanduser().resolve()


def _env_bool(name: str, default: bool) -> bool:
    return _env(name, "true" if default else "false").lower() in ("1", "true", "yes", "tak")


@dataclass(frozen=True)
class Settings:
    # Adresy widziane przez przeglądarkę (przy Selenium Grid: nazwy usług z docker-compose)
    base_url: str
    auth_base_url: str
    # Adresy widziane z hosta (requests, RequestsLibrary, Locust)
    api_url: str
    auth_api_url: str
    browser: str
    remote_url: str
    headless: bool
    window_width: int
    window_height: int
    # Musi być zgodna z TZ kontenerów w docker-compose.yml (progi pilności przypomnień liczone są od daty)
    timezone: str
    # Kultura en-US aplikacji
    ui_date_format: str
    root_user: str
    root_password: str
    # Dla docker stats w NFT-02
    container_main: str
    container_auth: str


SETTINGS = Settings(
    base_url=_env("LL_BASE_URL", "http://localhost:8080").rstrip("/"),
    auth_base_url=_env("LL_AUTH_BASE_URL", "http://localhost:8081").rstrip("/"),
    api_url=_env("LL_API_URL", "http://localhost:8080").rstrip("/"),
    auth_api_url=_env("LL_AUTH_API_URL", "http://localhost:8081").rstrip("/"),
    browser=_env("LL_BROWSER", "chrome"),
    remote_url=_env("LL_REMOTE_URL", ""),
    headless=_env_bool("LL_HEADLESS", False),
    window_width=int(_env("LL_WINDOW_WIDTH", "1440")),
    window_height=int(_env("LL_WINDOW_HEIGHT", "900")),
    timezone=_env("LL_TZ", "Europe/Warsaw"),
    ui_date_format=_env("LL_UI_DATE_FORMAT", "%m/%d/%Y"),
    root_user=_env("LL_ROOT_USER", "admin"),
    root_password=_env("LL_ROOT_PASSWORD", "Test1234!"),
    container_main=_env("LL_CONTAINER_MAIN", "lubelogger"),
    container_auth=_env("LL_CONTAINER_AUTH", "lubelogger-auth"),
)


def chrome_arguments(settings: Settings = SETTINGS) -> list[str]:
    arguments = [
        f"--window-size={settings.window_width},{settings.window_height}",
        "--lang=en-US",
        "--disable-search-engine-choice-screen",
        "--no-first-run",
    ]
    if settings.headless:
        arguments.append("--headless=new")
    return arguments


def create_webdriver(settings: Settings = SETTINGS):
    from selenium import webdriver

    options = webdriver.ChromeOptions()
    for argument in chrome_arguments(settings):
        options.add_argument(argument)
    if settings.remote_url:
        driver = webdriver.Remote(command_executor=settings.remote_url, options=options)
    else:
        driver = webdriver.Chrome(options=options)
    driver.set_window_size(settings.window_width, settings.window_height)
    return driver


BOOTSTRAP_MODAL_OPEN_JS = """
const el = document.getElementById(arguments[0]);
if (!el || !el.classList.contains('show')) { return false; }
if (!window.bootstrap || !window.bootstrap.Modal) { return true; }
const modal = window.bootstrap.Modal.getInstance(el);
return !!modal && modal._isTransitioning === false;
"""


def wait_until_modal_open(driver, modal_id: str, timeout: float = 30.0) -> None:
    """Klasa „show” pojawia się przed końcem animacji „fade”; dopiero potem Bootstrap przenosi fokus na modal."""
    from selenium.webdriver.support.ui import WebDriverWait

    WebDriverWait(driver, timeout).until(lambda d: d.execute_script(BOOTSTRAP_MODAL_OPEN_JS, modal_id))

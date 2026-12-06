"""Punkt uruchamiania testów LubeLogger: Robot Framework, NFT-01..NFT-04 i LLM-as-a-Judge."""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable

ALL_ORDER = ["ft", "nft01", "nft02", "nft03", "nft04", "capture", "judge"]
DESCRIPTIONS = {
    "ft": "Testy funkcjonalne FT-01..FT-15 (Robot Framework)",
    "nft01": "NFT-01 wydajność widoków (Navigation Timing)",
    "nft02": "NFT-02 wydajność API pod obciążeniem (Locust)",
    "nft03": "NFT-03 kontrola dostępu (pytest)",
    "nft04": "NFT-04 dostępność WCAG 2.1 AA (axe-core)",
    "capture": "Przechwycenie widoków dla LLM-as-a-Judge",
    "judge": "Ocena widoków przez LLM-as-a-Judge",
}
EPILOG = """\
przykłady:
  poetry run python run.py all --output-dir test_12
  poetry run python run.py ft --no-reset --include FT-05
  poetry run python run.py nft02 --run-time 3m
  poetry run python run.py judge --capture --repeats 3

Argumenty nieznane dla run.py trafiają bez zmian do uruchamianego narzędzia (robot, pytest, skrypt NFT/judge).
"""


def parse_args(argv: list[str]) -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(
        prog="run.py", allow_abbrev=False, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Uruchamia testy LubeLogger. Domyślnie przed testami odtwarza środowisko Docker od zera.")
    parser.add_argument("command", nargs="?", choices=["check", "info", *ALL_ORDER, "all"], metavar="POLECENIE",
                        help="check | info | ft | nft01 | nft02 | nft03 | nft04 | capture | judge | all")
    parser.add_argument("--output-dir", "-output_dir", dest="output_dir", default="results", metavar="KATALOG",
                        help="katalog na wszystkie artefakty przebiegu, tworzony automatycznie (domyślnie: results)")
    parser.add_argument("--no-reset", action="store_true",
                        help="pomiń docker compose down -v / up -d i testuj bieżący stan kontenerów")
    args, extra = parser.parse_known_args(argv)
    if args.command is None:
        parser.print_help()
        raise SystemExit(0)
    return args, extra


def robot_command(output_dir: Path, extra: list[str]) -> list[str]:
    return [PYTHON, "-m", "robot", "--pythonpath", ".", "--outputdir", str(output_dir / "robot"),
            "--xunit", "xunit.xml", "--loglevel", "DEBUG:INFO", *extra, "tests/suites"]


def step_command(name: str, output_dir: Path, extra: list[str]) -> list[str]:
    if name == "ft":
        return robot_command(output_dir, extra)
    if name == "nft03":
        return [PYTHON, "-m", "pytest", "nft/test_nft03_access_control.py", "-v", "-p", "no:cacheprovider",
                f"--junitxml={output_dir / 'nft' / 'nft03_junit.xml'}", *extra]
    scripts = {
        "nft01": "nft/nft01_navigation_timing.py",
        "nft02": "nft/nft02_load_test.py",
        "nft04": "nft/nft04_accessibility.py",
        "capture": "llm_judge/capture.py",
        "judge": "llm_judge/judge.py",
    }
    return [PYTHON, scripts[name], *extra]


def needs_application(command: str, extra: list[str]) -> bool:
    if command in ("check", "info"):
        return False
    if command == "judge":
        return "--capture" in extra
    return True


def compose_command() -> list[str]:
    if shutil.which("docker"):
        probe = subprocess.run(["docker", "compose", "version"], capture_output=True, text=True)
        if probe.returncode == 0:
            return ["docker", "compose"]
    if shutil.which("docker-compose"):
        return ["docker-compose"]
    raise RuntimeError("nie znaleziono Docker Compose (ani `docker compose`, ani `docker-compose`)")


def wait_for_selenium_grid(remote_url: str, timeout_s: float = 120.0) -> None:
    import requests

    status_url = remote_url.rstrip("/").removesuffix("/wd/hub") + "/status"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            if requests.get(status_url, timeout=5).json().get("value", {}).get("ready"):
                return
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2)
    raise RuntimeError(f"Selenium Grid {status_url} nie zgłosił gotowości w {timeout_s:.0f} s")


def reset_environment() -> int:
    from common.lubelogger_client import LubeLoggerClient, LubeLoggerError
    from common.settings import SETTINGS

    started = time.monotonic()
    print("\n=== Reset środowiska Docker (pominięcie: --no-reset) ===", flush=True)
    try:
        compose = [*compose_command(), "--project-directory", str(PROJECT_ROOT),
                   "-f", str(PROJECT_ROOT / "docker-compose.yml")]
        # Profil "grid" także przy down: inaczej kontener selenium z poprzedniego przebiegu by przetrwał.
        down = [*compose, "--profile", "grid", "down", "-v", "--remove-orphans"]
        up = [*compose, *(["--profile", "grid"] if SETTINGS.remote_url else []), "up", "-d"]
        for command in (down, up):
            print(f"$ {' '.join(command)}", flush=True)
            if subprocess.call(command, cwd=PROJECT_ROOT) != 0:
                raise RuntimeError(f"polecenie zakończone błędem: {' '.join(command)}")
        for label, url in (("instancja główna", SETTINGS.api_url), ("instancja auth", SETTINGS.auth_api_url)):
            LubeLoggerClient(url).wait_until_healthy(timeout_s=180)
            print(f"  gotowa: {label} ({url}/health)", flush=True)
        if SETTINGS.remote_url:
            wait_for_selenium_grid(SETTINGS.remote_url)
            print(f"  gotowy: Selenium Grid ({SETTINGS.remote_url})", flush=True)
    except (RuntimeError, LubeLoggerError, OSError) as error:
        print(f"BŁĄD resetu środowiska: {error}\n"
              "Sprawdź, czy Docker działa i czy masz do niego uprawnienia, albo uruchom ponownie z --no-reset.")
        return 1
    print(f"Środowisko gotowe po {time.monotonic() - started:.1f} s.", flush=True)
    return 0


def check_environment() -> int:
    from common.lubelogger_client import LubeLoggerClient, LubeLoggerError
    from common.settings import RESULTS_DIR, SETTINGS

    print("Konfiguracja (z .env lub wartości domyślnych):")
    for name in ("base_url", "auth_base_url", "api_url", "auth_api_url", "browser", "remote_url", "headless", "timezone"):
        print(f"  {name:14} = {getattr(SETTINGS, name)!r}")
    print(f"  {'results_dir':14} = {str(RESULTS_DIR)!r}")
    status = 0
    for label, url in (("instancja główna", SETTINGS.api_url), ("instancja auth", SETTINGS.auth_api_url)):
        client = LubeLoggerClient(url)
        try:
            client.wait_until_healthy(timeout_s=15)
            auth = "włączone" if client.auth_is_enabled() else "wyłączone"
            print(f"  OK   {label}: {url} (uwierzytelnianie {auth})")
        except (LubeLoggerError, OSError) as error:  # requests.RequestException dziedziczy po OSError
            print(f"  BŁĄD {label}: {url} -> {error}")
            status = 1
    if status:
        print("Aplikacja nie odpowiada: uruchom `docker compose up -d` albo run.py bez --no-reset.")
    return status


def command_output(command: list[str]) -> str:
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"niedostępne ({error})"
    output = (completed.stdout or completed.stderr).strip()
    return output if completed.returncode == 0 else f"niedostępne ({output[:200]})"


def collect_environment_info(output_dir: Path) -> int:
    packages = {}
    for package in ("robotframework", "robotframework-seleniumlibrary", "robotframework-requests", "selenium",
                    "locust", "pytest", "axe-selenium-python", "requests", "anthropic", "openai", "google-genai"):
        try:
            packages[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            packages[package] = "nie zainstalowano"
    image_format = "{{.Config.Image}} {{.Image}}"
    info = {
        "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "nieznany",
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
        "packages": packages,
        "docker": command_output(["docker", "version", "--format", "{{.Server.Version}}"]),
        "docker_compose": command_output(["docker", "compose", "version", "--short"]),
        "container_lubelogger": command_output(["docker", "inspect", "--format", image_format, "lubelogger"]),
        "container_lubelogger_auth": command_output(["docker", "inspect", "--format", image_format, "lubelogger-auth"]),
        "container_selenium": command_output(["docker", "inspect", "--format", image_format, "selenium"]),
    }
    try:
        from common.settings import SETTINGS, create_webdriver

        info["browser_target"] = {"base_url": SETTINGS.base_url, "remote_url": SETTINGS.remote_url or "lokalna przeglądarka",
                                  "headless": SETTINGS.headless}
        driver = create_webdriver()
        try:
            capabilities = driver.capabilities
            info["browser"] = {"name": capabilities.get("browserName"), "version": capabilities.get("browserVersion"),
                               "driver": (capabilities.get("chrome") or {}).get("chromedriverVersion", "nieznany")}
        finally:
            driver.quit()
    except Exception as error:  # brak przeglądarki nie może przerwać zbierania pozostałych danych
        info["browser"] = f"niedostępne ({error.__class__.__name__}: {error})"
    target = output_dir / "environment.json"
    target.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info, indent=2, ensure_ascii=False))
    print(f"Zapisano: {target}")
    return 0


def run_step(name: str, output_dir: Path, extra: list[str]) -> int:
    command = step_command(name, output_dir, extra)
    print(f"\n=== {DESCRIPTIONS[name]} ===\n$ {' '.join(command)}", flush=True)
    return subprocess.call(command, cwd=PROJECT_ROOT)


def run_all(output_dir: Path) -> int:
    if check_environment() != 0:
        return 1
    collect_environment_info(output_dir)
    outcomes = []
    for step in ALL_ORDER:
        started = time.monotonic()
        code = run_step(step, output_dir, [])
        outcomes.append((step, code, time.monotonic() - started))
    print("\n=== Podsumowanie uruchomienia (kody wyjścia procesów) ===")
    for step, code, elapsed in outcomes:
        verdict = "0 (bez niezaliczonych)" if code == 0 else f"{code} (są niezaliczone testy lub błąd, zob. wyniki)"
        print(f"  {DESCRIPTIONS[step]:52} {verdict:45} {elapsed:7.1f} s")
    print(f"Robot Framework zwraca liczbę niezaliczonych testów; szczegóły: {output_dir / 'robot' / 'log.html'}")
    print(f"Wszystkie artefakty: {output_dir}")
    return max(code for _, code, _ in outcomes)


def main(argv: list[str]) -> int:
    args, extra = parse_args(argv)
    output_dir = Path(args.output_dir).expanduser().resolve()
    # Ustawione przed importem common.settings: RESULTS_DIR w tym procesie i w podprocesach wskazuje output_dir.
    os.environ["LL_RESULTS_DIR"] = str(output_dir)
    sys.path.insert(0, str(PROJECT_ROOT))
    for sub_dir in ("robot", "nft"):
        (output_dir / sub_dir).mkdir(parents=True, exist_ok=True)

    if args.command == "check":
        return check_environment()
    if args.command == "info":
        return collect_environment_info(output_dir)
    if args.command == "all" and extra:
        print(f"Polecenie 'all' nie przyjmuje dodatkowych argumentów: {' '.join(extra)}")
        return 2
    if needs_application(args.command, extra) and not args.no_reset and reset_environment() != 0:
        return 1
    if args.command == "all":
        return run_all(output_dir)
    return run_step(args.command, output_dir, extra)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

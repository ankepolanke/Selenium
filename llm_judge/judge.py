"""LLM-as-a-Judge: ocena użyteczności i dostępności widoków wg rubryki (7 wymiarów, skala 1–5).

  1. capture.py zapisuje dla każdego widoku zrzut ekranu i uproszczony DOM;
  2. prompt (judge_prompt.txt) zawiera rubrykę z kotwicami skali i procedurę „najpierw dowody, potem ocena”;
  3. odpowiedź jest wymuszana schematem JSON (structured outputs) i walidowana lokalnie (jsonschema + reguły);
  4. każdy widok jest oceniany N razy (domyślnie 3), wynik to mediana z miarą rozrzutu;
  5. widok, którego dostawca nie ocenił (błąd API, brak środków, odpowiedź niepoprawna lub „Zadanie nie udane”),
     przechodzi do kolejnego dostawcy z kluczem w .env; przebieg kończy się błędem dopiero, gdy zawiodą wszyscy;
  6. zapisywane są surowe odpowiedzi, metadane modelu, SHA-256 promptu i historia prób u każdego dostawcy.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from common.settings import RESULTS_DIR  # noqa: E402
from providers import (JudgeConfigurationError, JudgeProviderError, create_provider,  # noqa: E402
                       provider_chain)

PROMPT_PATH = MODULE_DIR / "judge_prompt.txt"
RUBRIC_PATH = MODULE_DIR / "rubric.json"
SCHEMA_PATH = MODULE_DIR / "schema" / "verdict.schema.json"
CAPTURES_DIR = RESULTS_DIR / "judge" / "captures"
RUNS_DIR = RESULTS_DIR / "judge" / "runs"
MAX_ATTEMPTS_PER_REPEAT = 3
RETRY_DELAY_S = 5
TASK_SUCCEEDED = "Zadanie udane"
TASK_FAILED = "Zadanie nie udane"


class VerdictValidationError(ValueError):
    pass


class ProviderPool:
    """Tworzy dostawców przy pierwszym użyciu; dostawca z błędem konta lub konfiguracji nie dostaje kolejnych widoków."""

    def __init__(self) -> None:
        self._instances: dict[str, object] = {}
        self.disabled: dict[str, str] = {}

    def get(self, name: str, model: str):
        if name in self.disabled:
            raise JudgeConfigurationError(f"pominięty po wcześniejszym błędzie: {self.disabled[name]}")
        if name not in self._instances:
            try:
                self._instances[name] = create_provider(name, model)
            except JudgeConfigurationError as error:
                self.disabled[name] = str(error)
                raise
        return self._instances[name]


def load_prompt_sections(rubric: dict) -> tuple[str, str]:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    if "### SYSTEM" not in text or "### USER" not in text:
        raise ValueError("judge_prompt.txt musi zawierać sekcje '### SYSTEM' i '### USER'.")
    system_part, user_part = text.split("### USER", 1)
    system_prompt = system_part.replace("### SYSTEM", "", 1).strip()
    missing = [dimension["id"] for dimension in rubric["dimensions"] if dimension["id"] not in system_prompt]
    if missing:
        raise ValueError(f"judge_prompt.txt nie opisuje wymiarów z rubric.json: {missing}")
    return system_prompt, user_part.strip()


def render_user_prompt(template: str, meta: dict, dom_outline: str, rubric_version: str) -> str:
    replacements = {
        "{{VIEW_ID}}": meta["view_id"],
        "{{VIEW_NAME}}": meta["view_name"],
        "{{VIEW_PURPOSE}}": meta["purpose"],
        "{{VIEW_URL}}": meta["url"],
        "{{VIEWPORT}}": meta["viewport"],
        "{{SCOPE}}": meta["scope"],
        "{{RUBRIC_VERSION}}": rubric_version,
        "{{DOM_OUTLINE}}": dom_outline.strip(),
    }
    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)
    if "{{" in rendered:
        raise ValueError("W szablonie promptu pozostały niewypełnione znaczniki {{...}}.")
    return rendered


def validate_verdict(verdict: object, validator: Draft202012Validator, rubric: dict, view_id: str) -> None:
    errors = sorted(validator.iter_errors(verdict), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(f"{'/'.join(map(str, error.path)) or '(root)'}: {error.message}" for error in errors[:5])
        raise VerdictValidationError(f"Niezgodność ze schematem: {details}")
    assert isinstance(verdict, dict)
    if verdict["view_id"] != view_id:
        raise VerdictValidationError(f"view_id '{verdict['view_id']}' różni się od oczekiwanego '{view_id}'.")
    expected_ids = [dimension["id"] for dimension in rubric["dimensions"]]
    actual_ids = [dimension["id"] for dimension in verdict["dimensions"]]
    if actual_ids != expected_ids:
        raise VerdictValidationError(f"Wymiary {actual_ids} różnią się od rubryki {expected_ids} (komplet i kolejność).")


def _failed(attempt: dict, reason: str, disable_provider: bool = False) -> dict:
    attempt.update({"status": TASK_FAILED, "error": reason, "disable_provider": disable_provider})
    return attempt


def evaluate_with_provider(provider, view: dict, system_prompt: str, rubric: dict, validator: Draft202012Validator,
                           schema: dict, repeats: int, attempt_dir: Path) -> dict:
    """Wszystkie powtórzenia widoku u jednego dostawcy: mediana z ocen różnych modeli nie miałaby sensu."""
    attempt = {"provider": provider.name, "requested_model": provider.model, "status": None, "error": None,
               "runs": [], "failures": []}
    view_id = view["meta"]["view_id"]
    for repeat in range(1, repeats + 1):
        last_error = None
        for try_number in range(1, MAX_ATTEMPTS_PER_REPEAT + 1):
            started = time.monotonic()
            try:
                response = provider.evaluate(system_prompt, view["user_prompt"], view["image_png"], schema)
                validate_verdict(response.parsed, validator, rubric, view_id)
            except JudgeConfigurationError as error:
                attempt["failures"].append({"repeat": repeat, "attempt": try_number, "error": str(error)})
                return _failed(attempt, str(error), disable_provider=True)
            except (JudgeProviderError, VerdictValidationError, json.JSONDecodeError) as error:
                attempt["failures"].append({"repeat": repeat, "attempt": try_number, "error": str(error)})
                print(f"    powtórzenie {repeat}, próba {try_number}: {error}")
                last_error = error
                if try_number < MAX_ATTEMPTS_PER_REPEAT:
                    time.sleep(RETRY_DELAY_S * try_number)
                continue
            elapsed = round(time.monotonic() - started, 2)
            attempt_dir.mkdir(parents=True, exist_ok=True)
            (attempt_dir / f"raw_response_run{repeat}.txt").write_text(response.raw_text, encoding="utf-8")
            run = {"repeat": repeat, "attempt": try_number, "elapsed_s": elapsed, "metadata": response.metadata,
                   "verdict": response.parsed}
            (attempt_dir / f"verdict_run{repeat}.json").write_text(
                json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
            if response.parsed["task_status"] == TASK_FAILED:
                reason = f"model zwrócił „{TASK_FAILED}”: {response.parsed['overall_comment']}"
                attempt["failures"].append({"repeat": repeat, "attempt": try_number, "error": reason})
                return _failed(attempt, reason)
            attempt["runs"].append(run)
            print(f"    powtórzenie {repeat}: OK ({elapsed} s, model {response.metadata.get('served_model')})")
            break
        else:
            return _failed(attempt, f"powtórzenie {repeat}: {MAX_ATTEMPTS_PER_REPEAT} nieudane próby, "
                                    f"ostatni błąd: {last_error}")
    attempt["status"] = TASK_SUCCEEDED
    return attempt


def load_view(view_dir: Path, user_template: str, system_prompt: str, rubric: dict) -> dict:
    meta = json.loads((view_dir / "meta.json").read_text(encoding="utf-8"))
    dom_outline = (view_dir / "dom_outline.txt").read_text(encoding="utf-8")
    image_png = (view_dir / "screenshot.png").read_bytes()
    user_prompt = render_user_prompt(user_template, meta, dom_outline, rubric["rubric_version"])
    prompt_hash = hashlib.sha256((system_prompt + "\n" + user_prompt).encode("utf-8") + image_png).hexdigest()
    return {"meta": meta, "user_prompt": user_prompt, "image_png": image_png, "prompt_sha256": prompt_hash}


def attempts_overview(record: dict) -> list[dict]:
    return [{"provider": item["provider"], "requested_model": item["requested_model"], "status": item["status"],
             "error": item["error"], "valid_runs": len(item["runs"]), "failed_attempts": len(item["failures"])}
            for item in record["attempts"]]


def judge_view(pool: ProviderPool, chain: list[tuple[str, str]], view: dict, system_prompt: str, rubric: dict,
               validator: Draft202012Validator, schema: dict, repeats: int, view_output: Path) -> dict:
    meta = view["meta"]
    record = {"view_id": meta["view_id"], "view_name": meta["view_name"], "prompt_sha256": view["prompt_sha256"],
              "status": TASK_FAILED, "evaluated_by": None, "runs": [], "attempts": []}
    for name, model in chain:
        print(f"  dostawca {name} ({model})")
        try:
            provider = pool.get(name, model)
        except JudgeConfigurationError as error:
            record["attempts"].append({"provider": name, "requested_model": model, "status": TASK_FAILED,
                                       "error": str(error), "runs": [], "failures": []})
            print(f"    {TASK_FAILED}: {error}")
            continue
        attempt = evaluate_with_provider(provider, view, system_prompt, rubric, validator, schema, repeats,
                                         view_output / f"{name}_{model}".replace("/", "-").replace(":", "-"))
        if attempt.pop("disable_provider", False):
            pool.disabled[name] = attempt["error"]
        record["attempts"].append(attempt)
        if attempt["status"] == TASK_SUCCEEDED:
            record.update({"status": TASK_SUCCEEDED, "runs": attempt["runs"], "evaluated_by": {
                "provider": name,
                "requested_model": model,
                "served_models": sorted({str(run["metadata"].get("served_model")) for run in attempt["runs"]}),
            }})
            break
        print(f"    {TASK_FAILED}: {attempt['error']}")
    result = {key: value for key, value in record.items() if key not in ("runs", "attempts")}
    result["attempts"] = attempts_overview(record)
    (view_output / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return record


def aggregate_view(record: dict, rubric: dict) -> dict:
    dimensions = []
    weighted_sum = 0.0
    weight_total = 0.0
    for dimension in rubric["dimensions"]:
        all_scores = [next(item["score"] for item in run["verdict"]["dimensions"] if item["id"] == dimension["id"])
                      for run in record["runs"]]
        scores = [score for score in all_scores if score > 0]
        entry = {"id": dimension["id"], "name": dimension["name"], "source": dimension["source"],
                 "scores": all_scores, "not_assessable_runs": all_scores.count(0)}
        if scores:
            median = statistics.median(scores)
            entry.update({"median": median, "min": min(scores), "max": max(scores),
                          "spread": max(scores) - min(scores), "stable": (max(scores) - min(scores)) <= 1})
            weighted_sum += dimension["weight"] * median
            weight_total += dimension["weight"]
        else:
            entry.update({"median": None, "min": None, "max": None, "spread": None, "stable": None})
        dimensions.append(entry)
    severities = Counter(issue["severity"] for run in record["runs"] for item in run["verdict"]["dimensions"]
                         for issue in item["issues"])
    assessed = [entry for entry in dimensions if entry["stable"] is not None]
    return {
        "view_id": record["view_id"],
        "view_name": record["view_name"],
        "status": record["status"],
        "evaluated_by": record["evaluated_by"],
        "valid_runs": len(record["runs"]),
        "failed_attempts": sum(len(item["failures"]) for item in record["attempts"]),
        "provider_attempts": attempts_overview(record),
        "overall_weighted_median_score": round(weighted_sum / weight_total, 2) if weight_total else None,
        "stability_share": round(sum(1 for entry in assessed if entry["stable"]) / len(assessed), 2) if assessed else None,
        "issues_by_severity": {str(level): severities.get(level, 0) for level in range(5)},
        "dimensions": dimensions,
    }


def write_summary(output_dir: Path, summary: dict, rubric: dict) -> None:
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    dimension_ids = [dimension["id"] for dimension in rubric["dimensions"]]
    with (output_dir / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["view_id", "status", "provider", "model", "valid_runs"]
                        + [f"{dimension_id}_median" for dimension_id in dimension_ids] + ["overall", "stability_share"])
        for view in summary["views"]:
            medians = {entry["id"]: entry["median"] for entry in view["dimensions"]}
            writer.writerow([view["view_id"], view["status"], view["evaluated_by"]["provider"],
                             view["evaluated_by"]["requested_model"], view["valid_runs"]]
                            + [medians[dimension_id] for dimension_id in dimension_ids]
                            + [view["overall_weighted_median_score"], view["stability_share"]])
        for view in summary["failed_views"]:
            writer.writerow([view["view_id"], view["status"], "", "", 0] + [""] * len(dimension_ids) + ["", ""])
    chain = " → ".join(f"{item['provider']} ({item['model']})" for item in summary["providers_chain"])
    lines = [
        f"# LLM-as-a-Judge: {summary['status']}",
        "",
        f"Łańcuch dostawców: {chain}. Rubryka {summary['rubric_version']}, powtórzeń na widok: {summary['repeats']}, "
        f"uruchomienie: {summary['started_at']}.",
        "",
        "| Widok | Oceniający model | " + " | ".join(dimension["id"].split("_")[0] for dimension in rubric["dimensions"])
        + " | Ocena łączna | Stabilność |",
        "|---" * (len(rubric["dimensions"]) + 4) + "|",
    ]
    for view in summary["views"]:
        cells = []
        for entry in view["dimensions"]:
            if entry["median"] is None:
                cells.append("n/d")
            else:
                cells.append(f"{entry['median']:g} ({entry['min']}–{entry['max']})")
        evaluated_by = f"{view['evaluated_by']['provider']} / {', '.join(view['evaluated_by']['served_models'])}"
        lines.append(f"| {view['view_name']} | {evaluated_by} | " + " | ".join(cells)
                     + f" | {view['overall_weighted_median_score']} | {view['stability_share']} |")
    for view in summary["failed_views"]:
        lines.append(f"| {view['view_name']} | {TASK_FAILED} | " + " | ".join(["–"] * len(rubric["dimensions"]))
                     + " | – | – |")
    lines += ["", "Komórka: mediana (min–max) z powtórzeń; n/d = wymiar nie do oceny we wszystkich powtórzeniach.",
              "Stabilność: udział wymiarów, w których rozrzut ocen ≤ 1 pkt.", "", "## Próby u dostawców", ""]
    for view in summary["views"] + summary["failed_views"]:
        for item in view["provider_attempts"]:
            reason = f": {item['error']}" if item["error"] else ""
            lines.append(f"- {view['view_id']}, {item['provider']} ({item['requested_model']}): {item['status']}{reason}")
    (output_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="LLM-as-a-Judge dla widoków LubeLogger.")
    parser.add_argument("--provider", choices=["anthropic", "openai", "gemini"], default=None,
                        help="Dostawca główny; domyślnie zmienna LLM_PROVIDER (lub anthropic).")
    parser.add_argument("--model", default=None,
                        help="Model dostawcy głównego; domyślnie LLM_MODEL lub model domyślny dostawcy.")
    parser.add_argument("--no-fallback", action="store_true",
                        help="Tylko dostawca główny, bez przełączania na pozostałych z kluczem w .env.")
    parser.add_argument("--repeats", type=int, default=3, help="Liczba niezależnych ocen każdego widoku (domyślnie 3).")
    parser.add_argument("--views", nargs="+", default=None, help="Identyfikatory widoków (domyślnie wszystkie przechwycone).")
    parser.add_argument("--capture", action="store_true", help="Najpierw uruchom capture.py (zrzuty i DOM).")
    parser.add_argument("--dry-run", action="store_true", help="Tylko przygotuj prompty, bez wywołania API.")
    args = parser.parse_args()

    if args.capture:
        import capture

        capture_args = ["capture.py"] + (["--views", *args.views] if args.views else [])
        sys.argv = capture_args
        capture.main()

    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    system_prompt, user_template = load_prompt_sections(rubric)

    view_dirs = sorted(path for path in CAPTURES_DIR.glob("*") if (path / "meta.json").exists())
    if args.views:
        view_dirs = [path for path in view_dirs if path.name in args.views]
    if len(view_dirs) < 3:
        print(f"Znaleziono {len(view_dirs)} przechwyconych widoków w {CAPTURES_DIR}; wymagane co najmniej 3. "
              "Uruchom najpierw: python run.py capture (z tym samym --output-dir) albo judge --capture.")
        return 2

    chain = [] if args.dry_run else provider_chain(args.provider, args.model, fallback=not args.no_fallback)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    run_label = f"{stamp}_dry-run" if args.dry_run else f"{stamp}_" + "-".join(name for name, _ in chain)
    output_dir = RUNS_DIR / run_label
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "prompt_system.txt").write_text(system_prompt, encoding="utf-8")
    if chain:
        print("Łańcuch dostawców: " + " → ".join(f"{name} ({model})" for name, model in chain))

    summary = {"status": None, "providers_chain": [{"provider": name, "model": model} for name, model in chain],
               "repeats": args.repeats, "rubric_version": rubric["rubric_version"],
               "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "dry_run": args.dry_run,
               "views": [], "failed_views": [], "prompt_sha256": {}}
    pool = ProviderPool()
    for view_dir in view_dirs:
        view = load_view(view_dir, user_template, system_prompt, rubric)
        view_output = output_dir / view["meta"]["view_id"]
        view_output.mkdir(parents=True, exist_ok=True)
        (view_output / "prompt_user.txt").write_text(view["user_prompt"], encoding="utf-8")
        summary["prompt_sha256"][view["meta"]["view_id"]] = view["prompt_sha256"]
        if args.dry_run:
            continue
        print(f"Widok: {view_dir.name}")
        record = judge_view(pool, chain, view, system_prompt, rubric, validator, schema, args.repeats, view_output)
        if record["status"] == TASK_SUCCEEDED:
            summary["views"].append(aggregate_view(record, rubric))
        else:
            summary["failed_views"].append({"view_id": record["view_id"], "view_name": record["view_name"],
                                            "status": TASK_FAILED, "provider_attempts": attempts_overview(record)})
    summary["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    if args.dry_run:
        summary["status"] = "dry-run"
        (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Tryb --dry-run: prompty zapisano w {output_dir}")
        return 0
    summary["status"] = TASK_FAILED if summary["failed_views"] else TASK_SUCCEEDED
    write_summary(output_dir, summary, rubric)
    print(f"Wyniki: {output_dir}")
    print((output_dir / "summary.md").read_text(encoding="utf-8"))
    if summary["failed_views"]:
        failed = [view["view_id"] for view in summary["failed_views"]]
        print(f"{TASK_FAILED}: żaden dostawca z łańcucha nie ocenił widoków {failed}. "
              "Sprawdź klucze i saldo kont w .env (README, rozwiązywanie problemów).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

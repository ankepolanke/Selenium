# LubeLogger 1.7.5: testy automatyczne (Projekt 1: Selenium)

Testowanie i jakość oprogramowania (04TIN2-25S302O05245G), PWr. Przedmiot testów:
[LubeLogger](https://github.com/hargata/lubelog) 1.7.5 uruchomiony w Dockerze.

- 15 funkcjonalnych przypadków testowych (57 wykonań z wierszami tabel danych): Robot Framework + SeleniumLibrary + RequestsLibrary,
- 4 testy niefunkcjonalne (ISO/IEC 25010:2023): Navigation Timing, Locust, pytest, axe-core,
- LLM-as-a-Judge: ocena 4 widoków wg rubryki (7 wymiarów, skala 1–5), Anthropic / OpenAI / Gemini.

## Struktura repozytorium

```
├── run.py                   # jedno wejście do wszystkich testów (reset Dockera, --output-dir)
├── pyproject.toml           # zależności (Poetry), poetry.lock: wersje rozwiązane
├── docker-compose.yml       # lubelogger :8080 (bez logowania), lubelogger-auth :8081, profil "grid"
├── .env.example             # adresy, przeglądarka, dostawca i klucz LLM
├── common/                  # settings.py (konfiguracja LL_*), lubelogger_client.py (dane testowe przez API)
├── tests/
│   ├── suites/ui/           # FT-01..FT-13 (.robot)
│   ├── suites/api/          # FT-14, FT-15
│   ├── resources/pages/     # Page Object: lokatory i akcje widoków
│   ├── resources/*.resource # słowa kluczowe wspólne i REST API
│   ├── libraries/           # LubeLoggerLibrary.py: przygotowanie danych, daty, liczby z UI
│   └── variables/           # config.py, testdata.py
├── nft/                     # NFT-01..NFT-04
├── llm_judge/               # capture.py, judge.py, providers.py, judge_prompt.txt, rubric.json, schema/
└── report/                  # raport końcowy (LaTeX)
```

## Wymagania

- Docker z Compose v2 (`docker compose`); użytkownik musi mieć dostęp do demona (Linux: grupa `docker`),
- Python 3.12+ i [Poetry](https://python-poetry.org/docs/#installation) 2.x,
- Google Chrome (ChromeDriver pobiera Selenium Manager); wolne porty 8080, 8081 (oraz 4444, 7900 dla Grid),
- tylko dla LLM-as-a-Judge: klucz API co najmniej jednego dostawcy z dodatnim saldem konta (subskrypcja
  claude.ai to nie to samo co środki w Claude Console).

## Instalacja

```bash
poetry install
cp .env.example .env
```

`poetry.toml` wymusza środowisko w `.venv/` projektu. W `.env` ustaw dostawcę głównego `LLM_PROVIDER` (`anthropic`,
`openai`, `gemini`) i klucze (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`); pozostałe wartości działają
domyślnie. Plik `.env` nie trafia do repozytorium.

## Uruchamianie

```bash
poetry run python run.py all                          # wszystkie kroki do results/
poetry run python run.py all --output-dir test_12     # wszystkie kroki do test_12/
poetry run python run.py ft --include FT-05           # wybrany przypadek
poetry run python run.py nft02 --no-reset             # bez odtwarzania kontenerów
```

| Polecenie | Zakres |
|---|---|
| `check` | konfiguracja i stan obu instancji |
| `info` | wersje narzędzi, obrazów i przeglądarki do `environment.json` |
| `ft` | FT-01..FT-15 (Robot Framework) |
| `nft01` … `nft04` | Navigation Timing, obciążenie API (Locust, 3 min), kontrola dostępu (pytest), WCAG 2.1 AA (axe-core) |
| `capture` | zrzuty ekranu i uproszczony DOM widoków dla LLM-as-a-Judge |
| `judge` | ocena widoków przez LLM z przełączaniem dostawców (`--capture` najpierw przechwytuje widoki, `--dry-run` tylko składa prompty, `--no-fallback` tylko dostawca główny) |
| `all` | `check`, `info`, potem `ft`, `nft01`..`nft04`, `capture`, `judge`; nieudany krok nie przerywa kolejnych |

Flagi `run.py`:

- `--output-dir KATALOG` (alias `-output_dir`, domyślnie `results`): katalog tworzony automatycznie, do którego trafiają
  wszystkie artefakty przebiegu. Ścieżka względna liczy się od bieżącego katalogu. `run.py` przekazuje ją
  podprocesom przez zmienną `LL_RESULTS_DIR`.
- `--no-reset`: pomija reset środowiska. Domyślnie przed `ft`, `nft01`..`nft04`, `capture`, `all` i `judge --capture`
  wykonywane jest `docker compose down -v --remove-orphans`, `docker compose up -d` i oczekiwanie, aż `/health` obu
  instancji (oraz `/status` Selenium Grid, jeśli ustawiono `LL_REMOTE_URL`) zgłosi gotowość. `down -v` usuwa bazy
  obu instancji.

Pozostałe argumenty trafiają bez zmian do uruchamianego narzędzia (`robot`, `pytest`, skrypt NFT lub judge).
Kod wyjścia kroku `ft` to liczba niezaliczonych testów.

Zawartość katalogu wyników:

```
<output-dir>/
├── environment.json
├── robot/    output.xml, log.html, report.html, xunit.xml, selenium-screenshot-*.png
├── nft/      nft01_navigation_timing.{json,csv}, nft02_{stats,stats_history,failures,exceptions,docker_stats}.csv,
│             nft02_report.html, nft02_summary.json, nft03_junit.xml, nft04_accessibility.json, nft04_accessibility_summary.csv
└── judge/    captures/<widok>/{screenshot.png,dom_outline.txt,meta.json}
              runs/<data>_<dostawcy>/summary.{md,json,csv}, prompt_system.txt
              runs/<data>_<dostawcy>/<widok>/result.json, prompt_user.txt
              runs/<data>_<dostawcy>/<widok>/<dostawca>_<model>/verdict_runN.json, raw_response_runN.txt
```

## LLM-as-a-Judge: łańcuch dostawców

`judge.py` ocenia każdy widok 3 razy (`--repeats`) u jednego dostawcy i liczy medianę ocen wymiarów. Łańcuch to
dostawca główny (`--provider` lub `LLM_PROVIDER`, model z `--model` lub `LLM_MODEL`), a za nim pozostali w kolejności
anthropic, openai, gemini, o ile mają klucz w `.env` (model z `LLM_MODEL_<DOSTAWCA>` albo domyślny). Dostawca główny
jest próbowany zawsze, zapasowy bez klucza jest pomijany.

Dostawca nie ocenił widoku, gdy wystąpi:

- błąd konta lub konfiguracji (brak klucza lub pakietu SDK, HTTP 400/401/402/403/404, np. brak środków); taki dostawca
  nie dostaje już kolejnych widoków,
- trzy nieudane próby jednego powtórzenia: błąd przejściowy (429, 5xx, sieć), pusta odpowiedź, JSON niezgodny ze
  schematem `schema/verdict.schema.json`,
- odpowiedź modelu z `"task_status": "Zadanie nie udane"` (materiał nie pozwala ocenić widoku, np. nieczytelny zrzut).

Wtedy próba dostaje status „Zadanie nie udane” z przyczyną, a widok przechodzi do następnego dostawcy. Powtórzenia
jednego widoku nie mieszają modeli. Kto ostatecznie ocenił widok, zapisuje `<widok>/result.json` (`status`,
`evaluated_by`: dostawca, zadany i faktycznie użyty model, `attempts`: przebieg prób), kolumna „Oceniający model”
w `summary.md` i pola `evaluated_by`, `provider_attempts` w `summary.json`.

Kod wyjścia: 0, gdy każdy widok ocenił któryś dostawca; 1 („Zadanie nie udane”), gdy jakiegoś widoku nie ocenił żaden
dostawca z łańcucha; 2, gdy brakuje przechwyconych widoków. `--no-fallback` ogranicza łańcuch do dostawcy głównego.
`--dry-run` składa tylko prompty bez wywołań API.

## Selenium Grid (opcjonalnie)

Przeglądarka w kontenerze widzi aplikację pod nazwami usług, więc w `.env`:

```
LL_BASE_URL=http://lubelogger:8080
LL_AUTH_BASE_URL=http://lubelogger-auth:8080
LL_REMOTE_URL=http://localhost:4444
```

Z ustawionym `LL_REMOTE_URL` reset uruchamia także profil `grid`. Podgląd: http://localhost:7900 (noVNC, hasło `secret`).

## Oczekiwane niezaliczenia

Defekty LubeLoggera 1.7.5 potwierdzone w kodzie źródłowym aplikacji (szczegóły w raporcie, rozdział 6):

| Test | Przyczyna |
|---|---|
| FT-02 W2 | rok 1900 odrzucany (`parseInt(year) < 1900`), choć podpowiedź pola mówi „must be after 1900” |
| FT-07 W2, W4, W6 | pilność wg daty liczona względem `DateTime.Now`, a termin to północ: progi 0/7/30 dni przesunięte o dzień |
| FT-11 W3, W4 | wyszukiwanie przeszukuje JSON rekordu: `&` zakodowane jako `&`, nazwy pól pasują do zapytania |
| NFT-04 | obrazy bez `alt`, przycisk z samą ikoną, pole tagów bez etykiety (naruszenia critical/serious) |

## Rozwiązywanie problemów

- **Reset kończy się `permission denied`.** Użytkownik nie ma dostępu do demona Dockera (`sudo usermod -aG docker $USER`,
  potem ponowne zalogowanie) albo uruchom z `--no-reset` na ręcznie postawionych kontenerach.
- **`SessionNotCreatedException`.** Zaktualizuj Chrome albo użyj Selenium Grid.
- **Locust na końcu wypisuje `ValueError: I/O operation on closed file`.** Wyścig przy zamykaniu CSV w Locust;
  pliki są kompletne, NFT-02 ocenia je po zakończeniu procesu.
- **LLM: próby „Zadanie nie udane” w `summary.md`.** Sekcja „Próby u dostawców” podaje przyczynę dla każdego dostawcy.
  HTTP 401/403 oznacza brak lub nieważny klucz, HTTP 400 `credit balance is too low` konto API bez środków
  (Anthropic). Dopóki któryś dostawca z łańcucha ocenia widoki, przebieg kończy się kodem 0.
- **LLM: kod wyjścia 1.** Żaden dostawca nie ocenił co najmniej jednego widoku; dodaj klucz innego dostawcy do `.env`
  albo doładuj konto API.

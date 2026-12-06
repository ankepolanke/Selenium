"""Zmienne Robot Framework wyliczane z common/settings.py (LL_* ze środowiska lub z .env)."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from common.settings import SETTINGS, chrome_arguments  # noqa: E402

# Adresy widziane przez przeglądarkę
BASE_URL = SETTINGS.base_url
AUTH_BASE_URL = SETTINGS.auth_base_url
# Adresy widziane z hosta (RequestsLibrary); przy Selenium Grid różnią się od powyższych
API_URL = SETTINGS.api_url
AUTH_API_URL = SETTINGS.auth_api_url

BROWSER = SETTINGS.browser
# False oznacza przeglądarkę lokalną (SeleniumLibrary: remote_url=False)
REMOTE_URL = SETTINGS.remote_url if SETTINGS.remote_url else False
BROWSER_OPTIONS = ";".join(f'add_argument("{argument}")' for argument in chrome_arguments(SETTINGS))
WINDOW_WIDTH = SETTINGS.window_width
WINDOW_HEIGHT = SETTINGS.window_height

ROOT_USER = SETTINGS.root_user
ROOT_PASSWORD = SETTINGS.root_password

SELENIUM_TIMEOUT = "10s"
SELENIUM_IMPLICIT_WAIT = "0s"
MODAL_TIMEOUT = "10s"

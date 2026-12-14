import sys
import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

APP_FILE = PROJECT_ROOT / "app.py"
spec = importlib.util.spec_from_file_location("edukids_app", APP_FILE)

if spec is None or spec.loader is None:
    raise RuntimeError(f"Unable to load Flask application from {APP_FILE}")

edukids_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(edukids_app)
app = edukids_app.app


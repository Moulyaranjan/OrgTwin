"""User preferences, saved to a JSON file so they survive restarts."""
import json, os
from pathlib import Path

DEFAULTS = {"theme": "dark", "animation": True, "reduced_motion": False, "expand_nav": False, "tour_done": False}

def _path(): return Path(os.environ.get("ORGTWIN_PREFS") or Path(__file__).resolve().parent.parent / "preferences.json")

def load():
    try: saved = json.loads(_path().read_text())
    except (OSError, ValueError): saved = {}
    return {k: saved.get(k, v) if isinstance(saved.get(k, v), type(v)) else v for k, v in DEFAULTS.items()}

def save(**changes):
    data = {**load(), **{k: v for k, v in changes.items() if k in DEFAULTS}}
    try: _path().write_text(json.dumps(data))
    except OSError: pass
    return data

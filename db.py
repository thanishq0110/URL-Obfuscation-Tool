import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "instance" / "data"
HISTORY_FILE = DATA_DIR / "history.json"


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_json(filepath):
    _ensure_data_dir()
    if not filepath.exists():
        return [] if filepath == HISTORY_FILE else {}
    with open(filepath, "r") as f:
        try:
            return json.load(f)
        except (json.JSONDecodeError, ValueError):
            return [] if filepath == HISTORY_FILE else {}


def _save_json(filepath, data):
    _ensure_data_dir()
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)


def get_history():
    """Return list of all history entries, newest first."""
    history = _load_json(HISTORY_FILE)
    if isinstance(history, dict):
        history = [dict(v, id=int(k)) for k, v in history.items()]
    return sorted(history, key=lambda x: x.get("created_at", ""), reverse=True)


def add_history(original_url, obfuscated_url, level):
    """Add history entry and return entry dict with id."""
    import datetime

    history = _load_json(HISTORY_FILE)
    
    # Convert old dict format to list format if needed
    if isinstance(history, dict):
        history = [dict(v, id=int(k)) for k, v in history.items()]
    
    next_id = max([item.get("id", 0) for item in history], default=0) + 1

    entry = {
        "id": next_id,
        "original_url": original_url,
        "obfuscated_url": obfuscated_url,
        "level": level,
        "created_at": datetime.datetime.now().isoformat(),
    }
    history.append(entry)
    _save_json(HISTORY_FILE, history)

    return entry


def delete_history(entry_id):
    """Delete history entry by id. Return True if deleted."""
    history = _load_json(HISTORY_FILE)
    
    # Convert old dict format if needed
    if isinstance(history, dict):
        history = [dict(v, id=int(k)) for k, v in history.items()]
    
    initial_len = len(history)
    history = [item for item in history if item.get("id") != entry_id]
    
    if len(history) < initial_len:
        _save_json(HISTORY_FILE, history)
        return True
    return False


def init_db_for_app(app):
    """Create instance/data directories."""
    _ensure_data_dir()

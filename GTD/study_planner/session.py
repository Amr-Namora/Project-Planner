# study_planner/session.py
import os
import json
from pathlib import Path

SESSION_FILE = Path.home() / ".study_planner_session"

def save_session(user_id: int, username: str) -> None:
    """Write user session to disk."""
    SESSION_FILE.write_text(json.dumps({
        "user_id": user_id,
        "username": username,
    }))

def load_session() -> dict | None:
    """Read session from disk. Returns None if not logged in."""
    if not SESSION_FILE.exists():
        return None
    try:
        return json.loads(SESSION_FILE.read_text())
    except Exception:
        return None

def clear_session() -> None:
    """Delete session file (logout)."""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()

def get_current_user():
    """Get the Django User object for the current session.
    Returns None if not logged in or user not found."""
    from django.contrib.auth import get_user_model
    session = load_session()
    if not session:
        return None
    try:
        return get_user_model().objects.get(id=session["user_id"])
    except get_user_model().DoesNotExist:
        clear_session()
        return None
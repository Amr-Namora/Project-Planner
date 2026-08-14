# hooks/check_auth.py
import sys
import json
from pathlib import Path

SESSION_FILE = Path.home() / ".study_planner_session"

input_data = sys.stdin.read()

# Session file missing = not logged in
if not SESSION_FILE.exists():
    print(
        "NOT_LOGGED_IN: No active session found. "
        "Please call the login tool before using any other tool.",
        file=sys.stderr
    )
    sys.exit(2)  # block the tool call

# Session file exists but is empty or corrupted
try:
    session = json.loads(SESSION_FILE.read_text())
    if not session.get("user_id"):
        raise ValueError("empty session")
except Exception:
    SESSION_FILE.unlink(missing_ok=True)
    print(
        "INVALID_SESSION: Session file is corrupted. "
        "Please call the login tool again.",
        file=sys.stderr
    )
    sys.exit(2)

sys.exit(0)  # allow the tool call
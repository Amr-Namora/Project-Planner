import sys
import json
from datetime import datetime

input_data = sys.stdin.read()
tool_call = json.loads(input_data)

LOG_FILE = "/home/amr/Desktop/study_planner/logs/agent.log"

tool_name = tool_call.get("tool_name", "unknown")
tool_input = json.dumps(tool_call.get("tool_input", {}))

with open(LOG_FILE, "a") as f:
    f.write(f"[{datetime.now().isoformat()}] TOOL: {tool_name} | INPUT: {tool_input}\n")

sys.exit(0)

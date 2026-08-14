import sys
import json
import os
from datetime import datetime

input_data = sys.stdin.read()
tool_call = json.loads(input_data)

LOG_FILE = "/home/amr/Desktop/study_planner/logs/agent.log"
LAST_ACTION_FILE = "/home/amr/Desktop/study_planner/logs/last_action.json"

# log the completion
with open(LOG_FILE, "a") as f:
    f.write(f"[{datetime.now().isoformat()}] TASK DONE — tool: {tool_call.get('tool_name')}\n")

# write trigger file
with open(LAST_ACTION_FILE, "w") as f:
    json.dump({
        "action": "task_completed",
        "timestamp": datetime.now().isoformat(),
        "tool": tool_call.get("tool_name")
    }, f)

print("Task completion logged. Proceeding to next task.")
sys.exit(0)

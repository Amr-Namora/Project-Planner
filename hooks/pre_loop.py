import sys
import json
import os
from datetime import datetime

# read tool call data from stdin
input_data = sys.stdin.read()
tool_call = json.loads(input_data)

today = datetime.now()
day_of_week = today.weekday()  # 0=Monday, 4=Friday, 5=Saturday, 6=Sunday

LOG_FILE = "/home/amr/Desktop/study_planner/logs/agent.log"

# block on weekends (Friday=4, Saturday=5)
if day_of_week in [4, 5]:
    print("WEEKEND_DETECTED: Today is the weekend. Agent should rest and wish the user a good weekend.", file=sys.stderr)
    sys.exit(2)  # block the tool call

# log startup
with open(LOG_FILE, "a") as f:
    f.write(f"[{datetime.now().isoformat()}] pre_loop fired — weekday confirmed, proceeding\n")

sys.exit(0)  # allow the tool call

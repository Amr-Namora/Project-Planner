import subprocess
import sys
import os

def run_agent(prompt: str):
    """
    Run the Study Planner agent programmatically via Claude Code SDK.
    This is the proper SDK approach from the course.
    """
    result = subprocess.run(
        [
            "ollama",
            "run",
            "claude",
            "--model", "minimax-m2.5:cloud",
            "--print",
            "--dangerously-skip-permissions",
            prompt
        ],
        capture_output=True,
        text=True,
        cwd="/home/amr/Desktop/study_planner"
    )
    return result.stdout.strip()


def morning_loop():
    """Trigger the full morning study loop"""
    print("🌅 Starting morning study loop...")
    response = run_agent("/studyplan")
    print(response)


def mark_done():
    """Mark current task as done"""
    response = run_agent("/done")
    print(response)


def get_next():
    """Get next task"""
    response = run_agent("/nexttask")
    print(response)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "morning":
            morning_loop()
        elif command == "done":
            mark_done()
        elif command == "next":
            get_next()
        else:
            response = run_agent(" ".join(sys.argv[1:]))
            print(response)
    else:
        morning_loop()

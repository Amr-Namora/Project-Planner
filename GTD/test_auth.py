
import asyncio

from study_planner.mcp import login, logout, signup

async def run():

    # Create account

    result = await signup(username="amr1", password="test1234")

    print("Signup:", result)

    # Login

    result = await login(username="amr1", password="test1234")

    print("Login:", result)

    # Check session file exists

    from pathlib import Path

    session_file = Path.home() / ".study_planner_session"

    print("Session file exists:", session_file.exists())

    print("Session contents:", session_file.read_text())

    # Logout

    result = await logout()

    print("Logout:", result)

    print("Session file after logout:", session_file.exists())

asyncio.run(run())


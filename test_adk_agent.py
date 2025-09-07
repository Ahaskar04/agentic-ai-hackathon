# from adk_agent import agent

# print("Running ADK agent...")
# output = agent.run("Check the Meet screen")
# print("Result:", output)

import asyncio
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai.types import Content, Part
from adk_agent import agent  # Make sure this imports correctly

# Setup session + runner
session_service = InMemorySessionService()
runner = Runner(
    agent=agent,
    app_name="meet_ai_monitor_app",
    session_service=session_service
)

async def run_agent(user_message="Check the Meet screen"):
    print("[🔍] Calling ADK agent with Runner...")

    # ✅ Now includes required app_name
    await session_service.create_session(
        user_id="user123",
        session_id="session123",
        app_name="meet_ai_monitor_app"
    )

    content = Content(role="user", parts=[Part(text=user_message)])

    async for event in runner.run_async(
        user_id="user123",
        session_id="session123",
        new_message=content
    ):
        if event.is_final_response():
            print("[✅] Final Response:")
            print(event.content.parts[0].text)
            return event.content.parts[0].text


# Entry point
if __name__ == "__main__":
    asyncio.run(run_agent())

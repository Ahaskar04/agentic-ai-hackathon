from google.adk.agents import LlmAgent
from dotenv import load_dotenv
import sys
import os
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.artifacts import InMemoryArtifactService
from google.adk.sessions import InMemorySessionService

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

# Create a NEW session service instance for this state demonstration
session_service_stateful = InMemorySessionService()
artifact_service_stateful = InMemoryArtifactService()

from tools import (
    activity_tool,
    profile_tool
)

from prompt import prompt
import asyncio
import google.genai.types as types

# Load environment variables
load_dotenv()

# MODEL_GEMINI_2_0_FLASH = "gemini-2.0-flash-live-001"
MODEL_GEMINI_2_0_FLASH = "gemini-2.0-flash"

AGENT_MODEL = MODEL_GEMINI_2_0_FLASH

# Define a NEW session ID for this part of the tutorial
SESSION_ID_STATEFUL = "session_state_demo_001"
USER_ID_STATEFUL = "user_state_demo"
APP_NAME = "github_app"

github_agent = LlmAgent(
    # model=AGENT_MODEL,
    # Uncomment the line below to use a different model
    model=LiteLlm(model="openai/gpt-4o"),
    name = "GitHub_Interview_Agent",
    instruction = prompt,
    description="An intelligent technical interview assistant that transforms GitHub profiles into actionable interview insights. This agent analyzes a candidate's coding history, collaboration patterns, and technical expertise to generate targeted interview questions and strategic recommendations for hiring managers and technical interviewers.",
    tools=[activity_tool, profile_tool] 
)

runner = Runner(
    agent = github_agent,
    app_name= APP_NAME,
    session_service = session_service_stateful,
    artifact_service = artifact_service_stateful
)

async def call_agent_async(query: str, runner, user_id, session_id):
    """Sends a query to the agent and prints the final response."""
    print(f"\n>>> User   Query: {query}")
      # Prepare the user's message in ADK format
    content = types.Content(role='user', parts=[types.Part(text=query)])

    final_response_text = "Agent did not produce a final response." # Default

    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response():
          if event.content and event.content.parts:
             # Assuming text response in the first part
             final_response_text = event.content.parts[0].text
          elif event.actions and event.actions.escalate: # Handle potential errors/escalations
             final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
          # Add more checks here if needed (e.g., specific error codes)
          break 
    print(f"<<< Agent Response: {final_response_text}")

async def run_conversation():
   session_stateful = await session_service_stateful.create_session(
        app_name=APP_NAME,
        user_id=USER_ID_STATEFUL,
        session_id=SESSION_ID_STATEFUL,
    )
   await call_agent_async("analyse the github profile of ztjhz",
                           runner = runner,
                           user_id = USER_ID_STATEFUL,
                           session_id = SESSION_ID_STATEFUL,
                          )
   
   
if __name__ == "__main__":
    try:
        asyncio.run(run_conversation())
    except Exception as e:
        print(f"An error occurred: {e}")
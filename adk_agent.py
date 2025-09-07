
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm  # for OpenAI use


from tools import capture_and_analyze

from dotenv import load_dotenv
load_dotenv()

import os
api_key = os.getenv("OPENAI_API_KEY")
print("[DEBUG] Loaded key:", api_key)  # TEMP: Just for debugging




model = LiteLlm(
    model="openai/gpt-4o",  # or "openai/gpt-3.5-turbo"
    api_key=api_key
)

agent = Agent(
    name="meet_ai_monitor",
    model=model,  # Pass the LiteLLM object directly
    instruction="Use the capture_and_analyze tool to examine the Meet screen, give me the confidence and perplexity that the function returns also and flag out if perplexity is lower than 25.",
    description="Agent powered by OpenAI via LiteLLM.",
    tools=[capture_and_analyze]
)


import os
import json
import re
from dotenv import load_dotenv
from openai import OpenAI

from meet_handler import join_meet
from vision import capture_screenshot, extract_text
from config import MEET_URL

# 🔐 Load API key from .env file
load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")

# ⚙️ Initialize OpenAI client
client = OpenAI(api_key=openai_api_key)

# 🖼️ Reuse browser driver between calls
screenshot_driver = None

# 🎯 Prompt for judgment
gpt_judgment_system_prompt = """
You are an AI-monitoring agent for Google Meet. Your job is to analyze extracted screen text and determine:

1. Is the text likely AI-generated (copy-pasted or LLM-written)?
2. Is it suspicious or unnatural?
3. Should this be flagged?
4. Give a confidence score between 0–100.

Output format (strictly JSON):
{
  "verdict": "Flagged" or "Not Flagged",
  "reason": "...",
  "confidence": <int 0-100>
}
"""

def analyze_text_with_gpt(text: str) -> dict:
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": gpt_judgment_system_prompt},
                {"role": "user", "content": text}
            ],
            temperature=0.3,
        )
        raw_content = response.choices[0].message.content.strip()

        # Remove ```json code fences if any
        cleaned = re.sub(r"^```(json)?|```$", "", raw_content).strip()
        parsed = json.loads(cleaned)

        return parsed

    except json.JSONDecodeError as je:
        return {
            "verdict": "Analysis Failed",
            "reason": f"GPT JSON parsing error: {je}",
            "confidence": 0
        }
    except Exception as e:
        return {
            "verdict": "Analysis Failed",
            "reason": f"Error during GPT analysis: {e}",
            "confidence": 0
        }

def capture_and_analyze(interval: int = 60) -> dict:
    """
    Joins a Meet, takes a screenshot, extracts text using OCR,
    and analyzes the text using GPT for AI-generated detection.
    Returns the full dictionary expected by ADK agent.
    """
    global screenshot_driver
    if screenshot_driver is None:
        screenshot_driver = join_meet(MEET_URL)

    screenshot_path = capture_screenshot(screenshot_driver)
    extracted_text = extract_text(screenshot_path)

    gpt_result = analyze_text_with_gpt(extracted_text)

    # Map to legacy return format expected by agent
    is_generated = gpt_result.get("verdict", "") == "Flagged"
    perplexity = 15.0 if is_generated else 60.0  # Fake metric for now

    return {
        "extracted_text": extracted_text,
        "is_generated": is_generated,
        "perplexity": perplexity,
        "decision": gpt_result.get("verdict", "Analysis Failed"),
        "confidence": gpt_result.get("confidence", 0),
        "reason": gpt_result.get("reason", "No reason provided.")
    }

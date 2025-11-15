"""Application configuration for the backend scaffold."""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)

APP_NAME = "GoboBarrel Backend"
APP_VERSION = "0.1.0"
HEALTH_DETAIL = "backend up"

MODEL_NAME = "gemini-2.5-flash-lite"

DECISION24_INTERVAL_MINUTES = 15
DECISION24_STEP_COUNT = 96
DECISION24_DEFAULT_TIMEZONE = "UTC+02:00"
DECISION24_DEFAULT_PUMP_IDS = ["1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "2.4"]
DECISION24_HEURISTIC_VERSION = "llm-v1"
DECISION24_PROMPT_TEMPLATE_ID = "decision24-plan-v1"
DECISION24_ASSUMPTIONS = [
    "All pumps start in OFF state.",
    "Level L1 is treated as empty at plan start.",
]
DECISION24_LLM_TIMEOUT_SECONDS = 30
DECISION24_LLM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "plan_version": {"type": "string"},
        "steps": {
            "type": "array",
            "minItems": DECISION24_STEP_COUNT,
            "maxItems": DECISION24_STEP_COUNT,
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "timestamp": {"type": "string"},
                    "pump_states": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "is_on": {"type": "boolean"},
                                "frequency": {"type": ["number", "null"]},
                            },
                            "required": ["id", "is_on"],
                        },
                    },
                    "notes": {"type": "string"},
                },
                "required": ["index", "timestamp", "pump_states"],
            },
        },
        "notes": {"type": "string"},
    },
    "required": ["plan_version", "steps"],
}

VERTEX_AI_API_KEY = os.getenv("VERTEX_AI_API_KEY")
if not VERTEX_AI_API_KEY:
    raise RuntimeError("VERTEX_AI_API_KEY is missing. Add it to .env or the shell env.")

GENAI_CLIENT = genai.Client(
    api_key=VERTEX_AI_API_KEY,
    vertexai=True,
)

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

VERTEX_AI_API_KEY = os.getenv("VERTEX_AI_API_KEY")
if not VERTEX_AI_API_KEY:
    raise RuntimeError("VERTEX_AI_API_KEY is missing. Add it to .env or the shell env.")

GENAI_CLIENT = genai.Client(
    api_key=VERTEX_AI_API_KEY,
    vertexai=True,
)


DECISION24_LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "plan": {
            "type": "array",
            "description": "Ordered collection of 96 steps covering 24 hours",
            "minItems": 96,
            "maxItems": 96,
            "items": {
                "type": "object",
                "properties": {
                    "timestamp": {
                        "type": "string",
                        "format": "date-time",
                        "description": "End timestamp of the interval in ISO 8601 UTC",
                    },
                    "pumps": {
                        "type": "array",
                        "description": "Pump statuses for this interval",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {
                                    "type": "string",
                                    "description": "Unique pump identifier",
                                },
                                "is_on": {
                                    "type": "boolean",
                                    "description": "Whether the pump is currently on",
                                },
                                "frequency": {
                                    "type": "NUMBER",
                                    "description": "Operating frequency when the pump is on",
                                },
                            },
                            "required": ["id", "is_on"],
                        },
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reasoning for pump decisions at this timestamp",
                    },
                },
                "required": ["timestamp", "pumps", "reason"],
            },
        }
    },
    "required": ["plan"],
}

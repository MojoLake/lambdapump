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

# Pump scheduler configuration
FLOW_PRICE_CSV = BASE_DIR.parent / "flow&electricity24.csv"
VOLUME_LEVEL_CSV = BASE_DIR.parent / "volume-waterlevel.csv"
SCHEDULER_DAY_INDEX = 0
SCHEDULER_USE_MILP = False
SCHEDULER_MILP_TIMEOUT = 60

# OPC UA server configuration
OPCUA_ENABLED = os.getenv("OPCUA_ENABLED", "true").lower() == "true"
OPCUA_ENDPOINT = os.getenv("OPCUA_ENDPOINT", "opc.tcp://0.0.0.0:4840/lambdapump/server/")
OPCUA_NAMESPACE = os.getenv("OPCUA_NAMESPACE", "http://lambdapump.example.org")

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
        "intervals": {
            "type": "array",
            "description": "4 intervals covering 1 hour (15 min each)",
            "minItems": 4,
            "maxItems": 4,
            "items": {
                "type": "object",
                "properties": {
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
                            },
                            "required": ["id", "is_on"],
                        },
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reasoning for pump decisions at this interval",
                    },
                },
                "required": ["pumps", "reason"],
            },
        }
    },
    "required": ["intervals"],
}

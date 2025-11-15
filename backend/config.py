"""Application configuration for the backend scaffold."""

from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)

APP_NAME = "GoboBarrel Backend"
APP_VERSION = "0.1.0"
HEALTH_DETAIL = "backend up"

MODEL_NAME = "gemini-2.5-flash-lite"
VERTEX_AI_API_KEY = os.getenv("VERTEX_AI_API_KEY")
if not VERTEX_AI_API_KEY:
    raise RuntimeError("VERTEX_AI_API_KEY is missing. Add it to .env or the shell env.")

GENAI_CLIENT = genai.Client(
    api_key=VERTEX_AI_API_KEY,
    vertexai=True,
)

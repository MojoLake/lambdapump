"""Helper utilities for structured LLM interactions."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from google.genai import types

from config import GENAI_CLIENT, MODEL_NAME

logger = logging.getLogger(__name__)


@dataclass
class StructuredLLMResult:
    """Container returned by `generate_structured_json`."""

    payload: dict[str, Any]
    prompt_token_count: int | None = None
    candidate_token_count: int | None = None


def generate_structured_json(
    *, prompt: str, schema: dict[str, Any], model: str | None = None
) -> StructuredLLMResult:
    """Invoke Gemini with a JSON schema and return the parsed payload."""
    generation_config = types.GenerationConfig(
        response_mime_type="application/json",
        response_schema=schema,
    )

    logger.info("Invoking structured LLM request (model=%s)", model or MODEL_NAME)
    response = GENAI_CLIENT.models.generate_content(
        model=model or MODEL_NAME,
        contents=[prompt],
        config={
            "response_mime_type": "application/json",
            "response_schema": schema,
        },
    )

    raw_text = (response.text or "").strip()
    if not raw_text:
        raise RuntimeError("LLM returned an empty response.")

    usage = getattr(response, "usage_metadata", None)
    prompt_tokens = getattr(usage, "prompt_token_count", None) if usage else None
    completion_tokens = getattr(usage, "candidates_token_count", None) or getattr(
        usage, "candidates_tokens_count", None
    )

    payload = json.loads(raw_text)
    return StructuredLLMResult(
        payload=payload,
        prompt_token_count=prompt_tokens,
        candidate_token_count=completion_tokens,
    )

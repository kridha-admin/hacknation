"""Anthropic SDK wrapper — single client, retry, structured-JSON helper."""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from typing import Any

from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

log = logging.getLogger(__name__)

MODEL_ID = "claude-sonnet-4-6"  # locked. See STATUS.md.
MAX_TOKENS_DEFAULT = 4096


@lru_cache(maxsize=1)
def get_client() -> Anthropic:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    return Anthropic(api_key=key)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential_jitter(initial=1, max=8),
    reraise=True,
)
def claude_json(
    *,
    system: str,
    user: str,
    max_tokens: int = MAX_TOKENS_DEFAULT,
    temperature: float = 0.0,
) -> Any:
    """Call Claude and return parsed JSON. Retries on transient + parse errors.

    Strategy: include "Respond with JSON only" in system prompt; the model is reliable
    enough that we don't need a parser library. On parse failure, tenacity retries.
    """
    client = get_client()
    msg = client.messages.create(
        model=MODEL_ID,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    text = "".join(block.text for block in msg.content if getattr(block, "type", None) == "text")
    text = text.strip()
    # tolerate ```json fences
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    return json.loads(text)

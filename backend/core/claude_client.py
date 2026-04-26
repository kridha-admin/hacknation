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
    cache_system: bool = True,
) -> Any:
    """Call Claude and return parsed JSON. Retries on transient + parse errors.

    Prompt caching is enabled by default on the system prompt — our pass-1 /
    pass-2 / credential-normalize system prompts are stable across calls, so
    after the first warm-up the per-call cost drops by ~30-50% on input tokens.
    The cache TTL is ~5 minutes, which covers a demo session comfortably.
    """
    client = get_client()
    # System block must be a list of content parts when using cache_control.
    system_param = (
        [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        if cache_system
        else system
    )
    msg = client.messages.create(
        model=MODEL_ID,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_param,  # type: ignore[arg-type]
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

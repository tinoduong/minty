"""
Anthropic API client with prompt caching.

- categorize_batch: classify a list of transactions into categories
- generate_insights: produce monthly insight cards from spending summary
"""

import json
from typing import List, Optional

import anthropic

from app.config import settings
from app.core.logging import get_logger
from app.llm.prompts import build_categorization_prompt, build_insights_prompt

log = get_logger(__name__)

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def categorize_batch(
    transactions: List[dict],
    category_names: List[str],
) -> List[Optional[str]]:
    """
    Send a batch of sanitized transactions to Claude for categorization.

    Returns a list of category name strings (or None) aligned with input order.
    On any error returns a list of None — pipeline falls back to Uncategorized.
    """
    if not transactions:
        return []

    system_prompt, user_prompt = build_categorization_prompt(transactions, category_names)
    client = _get_client()

    log.info("llm_categorize_start", batch_size=len(transactions))

    try:
        response = client.messages.create(
            model=settings.llm_model,
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_prompt}],
        )

        raw = response.content[0].text.strip()
        results = json.loads(raw)

        log.info(
            "llm_categorize_done",
            batch_size=len(transactions),
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            cache_read=getattr(response.usage, "cache_read_input_tokens", 0),
        )

        if not isinstance(results, list) or len(results) != len(transactions):
            log.warning("llm_categorize_bad_response", raw=raw[:200])
            return [None] * len(transactions)

        return [r if isinstance(r, str) and r in category_names else None for r in results]

    except Exception as exc:
        log.error("llm_categorize_error", error=str(exc))
        return [None] * len(transactions)


def generate_insights(month: str, spending_data: dict) -> Optional[dict]:
    """
    Generate monthly insight cards from sanitized spending summary.

    Returns parsed insight dict or None on failure.
    """
    system_prompt, user_prompt = build_insights_prompt(month, spending_data)
    client = _get_client()

    log.info("llm_insights_start", month=month)

    try:
        response = client.messages.create(
            model=settings.llm_model,
            max_tokens=settings.llm_max_tokens,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_prompt}],
        )

        raw = response.content[0].text.strip()
        log.info("llm_insights_raw", month=month, stop_reason=response.stop_reason, raw_preview=raw[:200])
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        result = json.loads(raw)

        log.info(
            "llm_insights_done",
            month=month,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            cache_read=getattr(response.usage, "cache_read_input_tokens", 0),
        )

        return result

    except Exception as exc:
        log.error("llm_insights_error", month=month, error=str(exc))
        return None

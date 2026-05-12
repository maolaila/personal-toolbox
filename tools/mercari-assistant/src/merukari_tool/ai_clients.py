from __future__ import annotations

from typing import Any


def has_real_key(value: str | None) -> bool:
    if not value:
        return False
    return not value.startswith("PUT_") and value.strip() != ""


def identify_item_with_openai(config: dict[str, Any], image_paths: list[str]) -> dict[str, Any]:
    """Placeholder for Phase 2 OpenAI vision integration."""
    openai_config = config.get("ai", {}).get("openai", {})
    if not has_real_key(openai_config.get("api_key")):
        raise RuntimeError("OpenAI API key is not configured.")
    raise NotImplementedError("OpenAI vision integration is planned for Phase 2.")


def classify_candidates_with_deepseek(config: dict[str, Any], target: dict[str, Any], candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Placeholder for Phase 2/3 DeepSeek text classification integration."""
    deepseek_config = config.get("ai", {}).get("deepseek", {})
    if not has_real_key(deepseek_config.get("api_key")):
        raise RuntimeError("DeepSeek API key is not configured.")
    raise NotImplementedError("DeepSeek candidate classification is planned for Phase 2/3.")

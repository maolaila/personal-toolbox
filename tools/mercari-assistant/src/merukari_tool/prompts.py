from __future__ import annotations

import json
from typing import Any


def build_manual_chatgpt_prompt(code: str, filenames: list[str], config: dict[str, Any]) -> str:
    defaults = config.get("defaults", {})
    schema = {
        "code": code,
        "title_ja": "string, Mercari商品名, 40文字以内を目標",
        "description_ja": "string, 状態・サイズ・付属品・注意点を自然な日本語で記載",
        "category_guess": "string",
        "brand": "string or empty",
        "model_or_product_name": "string or empty",
        "color": "string or empty",
        "size": "string or empty",
        "condition_label": defaults.get("condition", "目立った傷や汚れなし"),
        "condition_notes": ["string"],
        "included_items": ["string"],
        "defects": ["string"],
        "mercari_search_keywords": ["string"],
        "price_notes": "string, 価格調査前なので空でもよい",
        "confidence": "low|medium|high",
        "needs_human_check": ["string"]
    }
    filenames_text = "\n".join(f"- {name}" for name in filenames)
    return f"""あなたは日本のMercari出品アシスタントです。

添付した contact sheet は商品コード {code} の写真です。
写真ラベルは {code}-1, {code}-2 の形式です。

目的:
Mercari出品用の商品情報を、下記JSONスキーマに厳密に合わせて返してください。

注意:
- わからない情報は推測しすぎず empty string または needs_human_check に入れてください。
- 禁止物、医薬品的効能、正規品保証など断定できない表現は避けてください。
- 無関係な検索キーワードを入れないでください。
- タイトルは長すぎない自然な日本語にしてください。
- JSON以外の文章は出力しないでください。

写真ファイル:
{filenames_text}

JSONスキーマ例:
{json.dumps(schema, ensure_ascii=False, indent=2)}
"""

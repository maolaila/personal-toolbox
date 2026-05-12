from __future__ import annotations

from pathlib import Path

from .config import AppConfig
from .db import get_photos, list_items, update_item
from .prompts import build_manual_chatgpt_prompt


def _load_pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("Pillow is required for contact sheet generation. Run: pip install pillow") from exc
    return Image, ImageDraw, ImageFont


def create_contact_sheet(code: str, image_paths: list[Path], output_path: Path) -> Path:
    Image, ImageDraw, ImageFont = _load_pillow()
    thumb_w, thumb_h = 360, 360
    label_h = 42
    columns = 2 if len(image_paths) <= 4 else 3
    rows = (len(image_paths) + columns - 1) // columns
    margin = 24
    gap = 18
    width = margin * 2 + columns * thumb_w + (columns - 1) * gap
    height = margin * 2 + rows * (thumb_h + label_h) + (rows - 1) * gap + 54
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
        small_font = ImageFont.truetype("arial.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    draw.text((margin, 12), f"{code} contact sheet", fill=(20, 20, 20), font=font)
    for idx, image_path in enumerate(image_paths, start=1):
        col = (idx - 1) % columns
        row = (idx - 1) // columns
        x = margin + col * (thumb_w + gap)
        y = margin + 54 + row * (thumb_h + label_h + gap)
        try:
            with Image.open(image_path) as img:
                img.thumbnail((thumb_w, thumb_h))
                background = Image.new("RGB", (thumb_w, thumb_h), (245, 245, 245))
                px = x + (thumb_w - img.width) // 2
                py = y + (thumb_h - img.height) // 2
                background.paste(img.convert("RGB"), (px - x, py - y))
                sheet.paste(background, (x, y))
        except Exception:
            draw.rectangle((x, y, x + thumb_w, y + thumb_h), outline=(220, 0, 0), width=3)
            draw.text((x + 12, y + 12), f"Cannot open\n{image_path.name}", fill=(180, 0, 0), font=small_font)
        draw.rectangle((x, y, x + thumb_w, y + thumb_h), outline=(180, 180, 180), width=1)
        label = f"{code}-{idx}: {image_path.name}"
        draw.text((x, y + thumb_h + 8), label[:42], fill=(30, 30, 30), font=small_font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=92)
    return output_path


def generate_sheets_and_prompts(config: AppConfig, conn) -> int:
    count = 0
    for item in list_items(conn):
        photos = get_photos(conn, int(item["id"]))
        image_paths = [Path(p["path"]) for p in photos]
        if not image_paths:
            continue
        code = str(item["code"])
        sheet_path = config.work_dir / "sheets" / f"{code}.jpg"
        prompt_path = config.work_dir / "prompts" / f"{code}.txt"
        create_contact_sheet(code, image_paths, sheet_path)
        prompt = build_manual_chatgpt_prompt(code, [p.name for p in image_paths], config.raw)
        prompt_path.write_text(prompt, encoding="utf-8")
        update_item(
            conn,
            int(item["id"]),
            {
                "sheet_path": str(sheet_path.resolve()),
                "prompt_path": str(prompt_path.resolve()),
            },
        )
        count += 1
    return count

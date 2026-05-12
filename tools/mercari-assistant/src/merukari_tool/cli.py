from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .config import ensure_work_dirs, load_config
from .db import connect, get_photos, init_db, list_items
from .review_server import run_review_server
from .scanner import scan_photos
from .sheets import generate_sheets_and_prompts


def main() -> None:
    parser = argparse.ArgumentParser(description="Mercari listing assistant")
    parser.add_argument("--config", default="config.local.json", help="Path to config JSON")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    scan = sub.add_parser("scan")
    scan.add_argument("--keep-existing", action="store_true", help="Do not reset current items before scanning")
    sub.add_parser("make-sheets")
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)
    sub.add_parser("export-approved")
    args = parser.parse_args()

    config = load_config(args.config)
    ensure_work_dirs(config)

    if args.command == "init-db":
        init_db(config.database)
        print(f"Initialized database: {config.database}")
        return

    init_db(config.database)
    if args.command == "scan":
        with connect(config.database) as conn:
            count = scan_photos(config, conn, reset=not args.keep_existing)
            conn.commit()
        print(f"Scanned {count} item groups from {config.photos_dir}")
        return

    if args.command == "make-sheets":
        with connect(config.database) as conn:
            count = generate_sheets_and_prompts(config, conn)
            conn.commit()
        print(f"Generated sheets and prompts for {count} items")
        return

    if args.command == "serve":
        run_review_server(config, args.host, args.port)
        return

    if args.command == "export-approved":
        output = export_approved(config)
        print(f"Exported approved items: {output}")
        return


def export_approved(config) -> Path:
    output = config.work_dir / "exports" / "approved_items.csv"
    statuses = {"approved", "approved_no_regen"}
    with connect(config.database) as conn:
        rows = [row for row in list_items(conn) if row["status"] in statuses]
        with output.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "code",
                    "title",
                    "description",
                    "category",
                    "brand",
                    "condition",
                    "price",
                    "photos",
                    "review_note",
                ],
            )
            writer.writeheader()
            for row in rows:
                photos = get_photos(conn, int(row["id"]))
                writer.writerow(
                    {
                        "code": row["code"],
                        "title": row["title"],
                        "description": row["description"],
                        "category": row["category"],
                        "brand": row["brand"],
                        "condition": row["condition_label"],
                        "price": "" if row["price"] is None else row["price"],
                        "photos": "|".join(p["path"] for p in photos),
                        "review_note": row["review_note"],
                    }
                )
    return output


if __name__ == "__main__":
    main()

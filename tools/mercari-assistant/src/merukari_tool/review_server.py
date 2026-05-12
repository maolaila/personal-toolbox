from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import AppConfig
from .db import connect, get_item, get_photos, list_items, update_item

STATUSES = [
    "pending",
    "approved",
    "approved_no_regen",
    "needs_regen",
    "partial_regen",
    "skipped",
    "parked",
]


def _esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def run_review_server(config: AppConfig, host: str, port: int) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._index()
            elif parsed.path.startswith("/item/"):
                self._item(parsed.path)
            elif parsed.path == "/asset":
                self._asset(parsed.query)
            else:
                self.send_error(404)

        def do_POST(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path.startswith("/item/") and parsed.path.endswith("/save"):
                self._save_item(parsed.path)
            elif parsed.path.startswith("/item/") and parsed.path.endswith("/import-json"):
                self._import_json(parsed.path)
            else:
                self.send_error(404)

        def _send_html(self, body: str, status: int = 200):
            payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _send_text(self, body: str, content_type: str = "text/plain; charset=utf-8"):
            payload = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _read_form(self) -> dict[str, str]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            parsed = parse_qs(raw, keep_blank_values=True)
            return {k: v[-1] for k, v in parsed.items()}

        def _index(self):
            with connect(config.database) as conn:
                items = list_items(conn)
            rows = []
            for item in items:
                price = "" if item["price"] is None else f'{item["price"]}円'
                rows.append(
                    f"""
                    <tr>
                      <td><a href="/item/{item['id']}">{_esc(item['code'])}</a></td>
                      <td>{_esc(item['status'])}</td>
                      <td>{_esc(item['title'])}</td>
                      <td>{_esc(item['category'])}</td>
                      <td>{_esc(price)}</td>
                      <td>{_esc(item['updated_at'])}</td>
                    </tr>
                    """
                )
            self._send_html(
                page(
                    "Mercari Listing Review",
                    f"""
                    <h1>Mercari Listing Review</h1>
                    <p class="muted">人工修改内容优先。只有 needs_regen / partial_regen 会触发后续 AI 重做。</p>
                    <table>
                      <thead><tr><th>Code</th><th>Status</th><th>Title</th><th>Category</th><th>Price</th><th>Updated</th></tr></thead>
                      <tbody>{''.join(rows)}</tbody>
                    </table>
                    """,
                )
            )

        def _item(self, path: str):
            item_id = int(path.strip("/").split("/")[1])
            with connect(config.database) as conn:
                item = get_item(conn, item_id)
                photos = get_photos(conn, item_id)
            if item is None:
                self.send_error(404)
                return
            options = "\n".join(
                f'<option value="{s}" {"selected" if s == item["status"] else ""}>{s}</option>' for s in STATUSES
            )
            sheet_html = ""
            if item["sheet_path"]:
                sheet_html = f'<img class="sheet" src="/asset?path={_esc(item["sheet_path"])}" alt="contact sheet">'
            photo_links = "".join(
                f'<li><a href="/asset?path={_esc(p["path"])}" target="_blank">{_esc(p["filename"])}</a></li>' for p in photos
            )
            prompt = ""
            if item["prompt_path"] and Path(item["prompt_path"]).exists():
                prompt = Path(item["prompt_path"]).read_text(encoding="utf-8")
            self._send_html(
                page(
                    f"Review {item['code']}",
                    f"""
                    <p><a href="/">Back</a></p>
                    <h1>{_esc(item['code'])}</h1>
                    <div class="grid">
                      <section>
                        {sheet_html}
                        <h2>Photos</h2>
                        <ul>{photo_links}</ul>
                        <h2>Prompt</h2>
                        <textarea readonly rows="16" onclick="this.select()">{_esc(prompt)}</textarea>
                      </section>
                      <section>
                        <form method="post" action="/item/{item_id}/save">
                          <label>Status</label>
                          <select name="status">{options}</select>
                          <label>Title</label>
                          <input name="title" value="{_esc(item['title'])}">
                          <label>Description</label>
                          <textarea name="description" rows="9">{_esc(item['description'])}</textarea>
                          <label>Category</label>
                          <input name="category" value="{_esc(item['category'])}">
                          <label>Brand</label>
                          <input name="brand" value="{_esc(item['brand'])}">
                          <label>Condition</label>
                          <input name="condition_label" value="{_esc(item['condition_label'])}">
                          <label>Price JPY</label>
                          <input name="price" type="number" value="{'' if item['price'] is None else _esc(item['price'])}">
                          <label>Regen fields</label>
                          <input name="regen_fields" placeholder="title,description,price" value="{_esc(item['regen_fields'])}">
                          <label>Review note</label>
                          <textarea name="review_note" rows="5">{_esc(item['review_note'])}</textarea>
                          <button type="submit">Save</button>
                        </form>
                        <h2>Import ChatGPT JSON</h2>
                        <form method="post" action="/item/{item_id}/import-json">
                          <textarea name="ai_json" rows="10" placeholder="Paste JSON here">{_esc(item['ai_json'])}</textarea>
                          <button type="submit">Import JSON</button>
                        </form>
                      </section>
                    </div>
                    """,
                )
            )

        def _save_item(self, path: str):
            item_id = int(path.strip("/").split("/")[1])
            form = self._read_form()
            price_text = form.get("price", "").strip()
            fields = {
                "status": form.get("status", "pending"),
                "title": form.get("title", ""),
                "description": form.get("description", ""),
                "category": form.get("category", ""),
                "brand": form.get("brand", ""),
                "condition_label": form.get("condition_label", ""),
                "price": int(price_text) if price_text else None,
                "review_note": form.get("review_note", ""),
                "regen_fields": form.get("regen_fields", ""),
            }
            with connect(config.database) as conn:
                update_item(conn, item_id, fields)
                conn.commit()
            self.send_response(303)
            self.send_header("Location", f"/item/{item_id}")
            self.end_headers()

        def _import_json(self, path: str):
            item_id = int(path.strip("/").split("/")[1])
            form = self._read_form()
            raw = form.get("ai_json", "").strip()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as exc:
                self._send_html(page("JSON error", f"<h1>JSON parse failed</h1><pre>{_esc(exc)}</pre><p><a href='/item/{item_id}'>Back</a></p>"), 400)
                return
            fields = {
                "ai_json": json.dumps(data, ensure_ascii=False, indent=2),
                "title": data.get("title_ja", ""),
                "description": data.get("description_ja", ""),
                "category": data.get("category_guess", ""),
                "brand": data.get("brand", ""),
                "condition_label": data.get("condition_label", ""),
            }
            with connect(config.database) as conn:
                update_item(conn, item_id, fields)
                conn.commit()
            self.send_response(303)
            self.send_header("Location", f"/item/{item_id}")
            self.end_headers()

        def _asset(self, query: str):
            path = parse_qs(query).get("path", [""])[0]
            target = Path(path).resolve()
            allowed_roots = [config.photos_dir.resolve(), config.work_dir.resolve()]
            if not any(target == root or root in target.parents for root in allowed_roots):
                self.send_error(403)
                return
            if not target.exists() or not target.is_file():
                self.send_error(404)
                return
            suffix = target.suffix.lower()
            if suffix in {".jpg", ".jpeg"}:
                content_type = "image/jpeg"
            elif suffix == ".png":
                content_type = "image/png"
            elif suffix == ".webp":
                content_type = "image/webp"
            else:
                content_type = "application/octet-stream"
            payload = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):  # noqa: A003
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Review server running at http://{host}:{port}")
    server.serve_forever()


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #222; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border-bottom: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
    input, textarea, select {{ box-sizing: border-box; width: 100%; margin: 6px 0 14px; padding: 8px; font: inherit; }}
    button {{ padding: 9px 14px; cursor: pointer; }}
    label {{ display: block; font-weight: 700; }}
    .muted {{ color: #666; }}
    .grid {{ display: grid; grid-template-columns: minmax(320px, 1fr) minmax(360px, 1fr); gap: 24px; align-items: start; }}
    .sheet {{ max-width: 100%; border: 1px solid #ccc; }}
    @media (max-width: 900px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
{body}
</body>
</html>"""

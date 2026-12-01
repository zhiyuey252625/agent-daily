"""Build a static, phone-friendly daily reader; no user history is published."""
import argparse
import datetime as dt
import json
from pathlib import Path
import struct
import zlib

import reader_core as core

ROOT = Path(__file__).resolve().parent
PUBLIC_FIELDS = {"title", "url", "published", "publisher", "source", "kind", "reading_minutes", "word_count", "topics", "guide", "question", "exercise", "excerpt", "verified_at", "recommended_on", "why"}


def public_article(article):
    return {key: value for key, value in article.items() if key in PUBLIC_FIELDS}


def icon_png(size):
    """Draw a simple book mark using only Python's standard library."""
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            px, py = x / size, y / size
            color = (27, 83, 66)
            # Keep artwork inside the maskable icon safe area.
            book = .25 <= px <= .75 and .29 <= py <= .69
            crease = .485 <= px <= .515 and .29 <= py <= .71
            line = (.32 <= px <= .43 or .57 <= px <= .68) and any(abs(py - k) < .012 for k in (.40, .48, .56))
            if book:
                color = (244, 247, 231)
            if crease or line:
                color = (27, 83, 66)
            rows.extend(color)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


def build(output=ROOT / "site", data_dir=ROOT / "data", refresh=True, offset=8):
    output, data_dir = Path(output), Path(data_dir)
    timezone = dt.timezone(dt.timedelta(hours=offset))
    core.local_today = lambda: dt.datetime.now(timezone).date().isoformat()
    reader = core.Reader(data_dir)
    if refresh:
        reader.refresh()
    state = reader.state()
    # Keep the repository's persistent history limited to public article fields too.
    core.atomic_json(data_dir / "history.json", {"history": [public_article(a) for a in state["history"]]})
    articles = [public_article(article) for article in state["history"][:180]]
    current = next((a for a in articles if a.get("recommended_on") == core.local_today()), None)
    payload = {"version": 1, "generated_at": core.now_iso(), "today": core.local_today(),
               "utc_offset_hours": offset, "article": current, "history": articles,
               "sources": core.SOURCES, "source_status": state["source_status"],
               "message": state["message"] if refresh else "已载入随包提供的真实文章记录；发布后由服务器每天更新。",
               "status": state["status"], "warnings": state["warnings"]}
    output.mkdir(parents=True, exist_ok=True)
    core.atomic_json(output / "daily.json", payload)
    # Bootstrap allows instant first paint and a complete local preview.
    encoded = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    (output / "bootstrap.js").write_text("globalThis.AGENT_DAILY_BOOTSTRAP=" + encoded + ";\n", encoding="utf-8")
    for size in (192, 512):
        (output / f"icon-{size}.png").write_bytes(icon_png(size))
    print(f"Built {len(articles)} public articles; today's recommendation: {bool(current)}; output: {output}")
    if refresh and state["status"] == "error":
        # Preserve usable cached content, but do not report a broken updater as healthy.
        raise RuntimeError("Article refresh failed: " + state["message"])
    if refresh and state["source_status"] and not any(s["ok"] for s in state["source_status"]):
        raise RuntimeError("All article sources are unreachable; cached content was retained")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-refresh", action="store_true")
    parser.add_argument("--utc-offset", type=float, default=8, help="Daily editorial date offset; default China Standard Time")
    args = parser.parse_args()
    build(refresh=not args.no_refresh, offset=args.utc_offset)

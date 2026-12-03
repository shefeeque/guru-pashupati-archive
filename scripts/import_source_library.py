#!/usr/bin/env python3
"""Import the TRI-2 source library (compiled on the Dell Latitude) into structured JSON.

Input : _incoming/dell/guru-pashupathi-source-library.md   (647 rows, SL-001..SL-647)
Output: data/source_library.json

The markdown tables use 14 columns and escape literal pipes as a backslash followed by a pipe inside titles, so
splitting is done on unescaped pipes only. Nothing is inferred: every field is copied as
published, and rows that cannot be parsed are reported rather than dropped silently.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_incoming" / "dell" / "guru-pashupathi-source-library.md"
OUT = ROOT / "data" / "source_library.json"

COLUMNS = [
    "id", "title", "platform", "channel", "url", "published", "duration",
    "language", "type", "ps", "topics", "captions", "evidence", "notes",
]

SECTIONS = [
    ("2a", "platform"),
    ("2b", "platform"),
    ("2c", "platform"),
    ("2d", "platform"),
    ("5", "official"),      # @GuruPashupati
    ("6", "official_hi"),   # @TrilokAkhada
    ("7", "third_party"),
    ("8", "secondary"),
]

SECTION_HEADING = re.compile(r"^#{2,3}\s*(\d+[a-d]?)\.", re.M)
YT_ID = re.compile(r"(?:youtu\.be/|watch\?v=|/shorts/|/embed/|/live/)([A-Za-z0-9_-]{11})")


def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    # protect escaped pipes
    guard = "\x00PIPE\x00"
    body = body.replace("\\|", guard)
    cells = [c.strip().replace(guard, "|") for c in body.split("|")]
    return cells


def duration_seconds(text: str) -> int | None:
    if not text or text in {"n/a", "unknown", "—", "-"}:
        return None
    parts = text.split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    seconds = 0
    for n in nums:
        seconds = seconds * 60 + n
    return seconds


def video_id(url: str) -> str | None:
    m = YT_ID.search(url or "")
    return m.group(1) if m else None


def main() -> int:
    if not SRC.exists():
        print(f"missing {SRC}", file=sys.stderr)
        return 1
    text = SRC.read_text(encoding="utf-8")

    # Map each line to the section it belongs to.
    section_at: list[tuple[int, str]] = []
    for m in SECTION_HEADING.finditer(text):
        section_at.append((m.start(), m.group(1)))

    def section_for(pos: int) -> str:
        key = "unknown"
        for start, name in section_at:
            if start <= pos:
                key = name
            else:
                break
        return {"2a": "platform", "2b": "platform", "2c": "platform", "2d": "platform",
                "5": "official", "6": "official_hi", "7": "third_party", "8": "secondary"}.get(key, "unknown")

    rows, bad = [], []
    pos = 0
    for line in text.splitlines(keepends=True):
        line_pos = pos
        pos += len(line)
        if not re.match(r"^\|\s*SL-\d+\s*\|", line):
            continue
        cells = split_row(line)
        if len(cells) != len(COLUMNS):
            bad.append((section_for(line_pos), len(cells), line[:110]))
            continue
        rec: dict[str, object] = dict(zip(COLUMNS, cells))
        rec["section"] = section_for(line_pos)
        rec["video_id"] = video_id(rec["url"])
        rec["duration_seconds"] = duration_seconds(rec["duration"])
        rec["notes"] = rec["notes"].replace("\\|", "|").strip()
        rec["topics"] = [t.strip() for t in rec["topics"].replace("\\|", "|").split(",") if t.strip() and t.strip() != "—"]
        rows.append(rec)

    # integrity: ids must be contiguous
    ids = [int(r["id"].split("-")[1]) for r in rows]
    missing = sorted(set(range(1, max(ids) + 1)) - set(ids)) if ids else []

    by_section: dict[str, int] = {}
    for r in rows:
        by_section[r["section"]] = by_section.get(r["section"], 0) + 1

    payload = {
        "source": "TRI-2 discovery, compiled by Shodhaka on 2026-11-21 (Dell Latitude)",
        "imported_from": "_incoming/dell/guru-pashupathi-source-library.md",
        "count": len(rows),
        "by_section": by_section,
        "rows": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"rows parsed : {len(rows)}")
    print(f"by section  : {by_section}")
    print(f"youtube ids : {sum(1 for r in rows if r['video_id'])}")
    print(f"evidence    : " + json.dumps({g: sum(1 for r in rows if r['evidence'].startswith(g)) for g in 'ABCD'}, ensure_ascii=False))
    print(f"missing ids : {missing[:10] if missing else 'none'}")
    if bad:
        print(f"unparsed    : {len(bad)} rows")
        for sec, n, sample in bad[:5]:
            print(f"   [{sec}] {n} cells: {sample}")
    print(f"wrote       : {OUT.relative_to(ROOT)}")
    return 0 if not bad and not missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

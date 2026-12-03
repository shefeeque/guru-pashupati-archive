#!/usr/bin/env python3
"""Merge the TRI-2 source library with the locally harvested channel dataset.

Inputs
  data/source_library.json  647 catalogued rows (Dell Latitude program, SL-001..SL-647)
  data/videos_enriched.json 215 videos harvested here with transcripts + views

Output
  data/catalogue.json  one record per recording: library rows, enriched fields merged in.
                       Records present only in the local dataset are kept and flagged
                       `library_missing` so drift is visible instead of silent.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "data" / "source_library.json"
ENR = ROOT / "data" / "videos_enriched.json"
OUT = ROOT / "data" / "catalogue.json"

SECTION_ORDER = {"official": 0, "official_hi": 1, "third_party": 2, "secondary": 3, "platform": 4}


def norm_language(raw: str) -> str:
    if not raw:
        return "unknown"
    low = raw.lower()
    for code, name in (("hi", "hi"), ("kn", "kn"), ("ta", "ta"), ("te", "te"), ("en", "en")):
        if low.startswith(code):
            return name
    return "unknown"


def main() -> int:
    lib = json.loads(LIB.read_text(encoding="utf-8"))
    enr = json.loads(ENR.read_text(encoding="utf-8"))
    videos = enr["videos"] if isinstance(enr, dict) else enr
    by_id = {v["id"]: v for v in videos}

    records, seen = [], set()
    for row in lib["rows"]:
        vid = row["video_id"]
        rid = vid or row["id"]
        if rid in seen:
            continue
        seen.add(rid)
        e = by_id.get(vid) if vid else None
        rec = {
            "id": rid,
            "sl_id": row["id"],
            "title": row["title"] or (e or {}).get("title"),
            "url": f"https://youtu.be/{vid}" if vid else row["url"],
            "platform": row["platform"],
            "channel": row["channel"],
            "section": row["section"],
            "kind": row["type"],
            "ps": row["ps"],
            "evidence": (row["evidence"] or "D")[:1],
            "published": row["published"] if row["published"] not in {"", "unknown", "n/a"} else (e or {}).get("upload_date"),
            "duration_seconds": row["duration_seconds"] or (e or {}).get("duration_seconds"),
            "language": norm_language(row["language"]),
            "language_raw": row["language"],
            "topics": row["topics"],
            "captions": row["captions"],
            "has_transcript": bool((e or {}).get("has_transcript")),
            "video_id": vid,
            "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else None,
            "views": (e or {}).get("view_count"),
            "categories": (e or {}).get("categories", []),
            "is_short": (e or {}).get("is_short"),
            "notes": row["notes"],
        }
        records.append(rec)

    # local videos the library does not list (channel drift in either direction)
    extra = [v for v in videos if v["id"] not in seen]
    for v in extra:
        seen.add(v["id"])
        records.append({
            "id": v["id"],
            "sl_id": None,
            "title": v["title"],
            "url": v.get("url") or f"https://youtu.be/{v['id']}",
            "platform": "YouTube",
            "channel": "Guru Pashupati",
            "section": "official",
            "kind": "teaching",
            "ps": "P",
            "evidence": "A",
            "published": v.get("upload_date"),
            "duration_seconds": v.get("duration_seconds"),
            "language": norm_language(v.get("language") or ""),
            "language_raw": v.get("language") or "unknown",
            "topics": [],
            "captions": "yes" if v.get("has_transcript") else "unknown",
            "has_transcript": bool(v.get("has_transcript")),
            "video_id": v["id"],
            "thumb": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg",
            "views": v.get("view_count"),
            "categories": v.get("categories", []),
            "is_short": v.get("is_short"),
            "notes": "present in local dataset, absent from the TRI-2 source library",
            "library_missing": True,
        })

    records.sort(key=lambda r: (SECTION_ORDER.get(r["section"], 9), r["published"] or "", r["id"]))

    by_section = Counter(r["section"] for r in records)
    by_evidence = Counter(r["evidence"] for r in records)
    summary = {
        "total": len(records),
        "youtube": sum(1 for r in records if r["video_id"]),
        "by_section": dict(by_section),
        "by_evidence": dict(sorted(by_evidence.items())),
        "with_transcript": sum(1 for r in records if r["has_transcript"]),
        "library_rows": lib["count"],
        "library_missing": len(extra),
        "sections": {
            "official": "Official channel @GuruPashupati",
            "official_hi": "Official Hindi channel @TrilokAkhada",
            "third_party": "Third-party recordings (interviews, podcasts, stage talks)",
            "secondary": "Clips, Shorts, promos, re-edits, re-uploads",
            "platform": "Platforms, profiles and non-YouTube items",
        },
        "evidence_legend": {
            "A": "official channel or platform",
            "B": "third-party item that clearly names and features him",
            "C": "clip, re-edit or alias-only attribution",
            "D": "unverified",
        },
    }

    OUT.write_text(json.dumps({"summary": summary, "items": records}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"catalogue   : {summary['total']} records ({summary['youtube']} YouTube)")
    print(f"by section  : {summary['by_section']}")
    print(f"by evidence : {summary['by_evidence']}")
    print(f"transcripts : {summary['with_transcript']}")
    print(f"library-only drift: {summary['library_missing']}")
    print(f"wrote       : {OUT.relative_to(ROOT)} ({OUT.stat().st_size/1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Turn raw YouTube json3 captions into clean, timestamped transcripts.

Input:  data/transcripts/raw/<id>.<lang>.json3   (written by fetch_transcripts.py)
Output: data/transcripts/<id>.json               {"id","lang","segments":[{t,text}],"words"}
        data/transcripts_index.json              [[id, "full searchable text"], ...]

YouTube auto-captions emit a rolling window: every event repeats the tail of the
previous one. Text is de-duplicated per event, then merged into ~12 second segments
so a page shows readable paragraphs instead of 2,400 single lines.

Usage: python3 scripts/build_transcripts.py
"""

import json
import re
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA = PROJECT_ROOT / "data"
RAW = DATA / "transcripts" / "raw"
OUT = DATA / "transcripts"

PREFER = ["en-orig", "hi-orig", "en", "hi"]
SEGMENT_SECONDS = 12
SEGMENT_WORDS = 45
TAG_RE = re.compile(r"<[^>]+>")


def pick_raw(vid):
    for lang in PREFER:
        f = RAW / f"{vid}.{lang}.json3"
        if f.exists():
            return f, lang
    files = sorted(RAW.glob(f"{vid}.*.json3"))
    return (files[0], files[0].stem.split(".")[-1]) if files else (None, None)


def clean(text):
    return re.sub(r"\s+", " ", TAG_RE.sub("", text)).strip()


def parse(path):
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    events = data.get("events") or []
    # de-duplicate rolling window, keep (start_ms, text)
    lines, seen_tail = [], ""
    for e in events:
        segs = e.get("segs") or []
        text = clean("".join(s.get("utf8", "") for s in segs))
        if not text or not re.search(r"\w", text):
            continue
        # drop an event whose text is the tail of the previous one
        if text == seen_tail or (seen_tail.endswith(text) and len(text) < 80):
            continue
        start = e.get("tStartMs", 0)
        if lines and text.startswith(seen_tail) and seen_tail:
            text = text[len(seen_tail):].strip()
            if not text:
                seen_tail = clean("".join(s.get("utf8", "") for s in segs))
                continue
        lines.append((start / 1000.0, text))
        seen_tail = text

    # merge into readable segments
    segments, buf, buf_start, buf_words, last_t = [], [], None, 0, None
    for t, text in lines:
        if not text:
            continue
        if buf_start is None:
            buf_start = t
        buf.append(text)
        buf_words += len(text.split())
        last_t = t
        if (last_t - buf_start) >= SEGMENT_SECONDS or buf_words >= SEGMENT_WORDS:
            segments.append({"t": int(round(buf_start)), "text": " ".join(buf).strip()})
            buf, buf_start, buf_words = [], None, 0
    if buf:
        segments.append({"t": int(round(buf_start or 0)), "text": " ".join(buf).strip()})

    # de-duplicate segments that ended up identical after merging
    dedup, prev = [], None
    for s in segments:
        if s["text"] and s["text"] != prev:
            dedup.append(s)
            prev = s["text"]
    return dedup


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    vids = [v["id"] for v in json.loads((DATA / "videos_enriched.json").read_text(encoding="utf-8"))["videos"]]

    index, made, words_total, skipped = [], 0, 0, []
    langs = Counter()
    for vid in vids:
        path, lang = pick_raw(vid)
        if not path:
            skipped.append(vid)
            continue
        try:
            segments = parse(path)
        except Exception as e:
            print(f"  parse fail {vid}: {e}")
            skipped.append(vid)
            continue
        if not segments:
            skipped.append(vid)
            continue
        words = sum(len(s["text"].split()) for s in segments)
        out = {"id": vid, "lang": lang, "words": words, "segments": segments}
        (OUT / f"{vid}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        index.append([vid, " ".join(s["text"] for s in segments)])
        made += 1
        words_total += words
        langs[lang] += 1

    (DATA / "transcripts_index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )
    size = (DATA / "transcripts_index.json").stat().st_size
    print(f"transcripts: {made}/{len(vids)} videos, {words_total:,} words, langs={dict(langs)}")
    print(f"index: {size/1024:.0f} KB")
    print(f"no transcript: {len(skipped)}")


if __name__ == "__main__":
    main()

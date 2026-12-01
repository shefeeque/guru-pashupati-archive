#!/usr/bin/env python3
"""
Build the canonical dataset for the Guru Pashupati archive.

Inputs (all cached on disk, so this is fast and repeatable):
  data/channel_videos_raw.json     - yt-dlp channel dump (id, title, duration, thumbnails)
  data/metadata_cache/<id>.json    - per-video metadata (upload date, views, tags, description)
  data/playlist_cache/<pl_id>.json - playlist membership (video ids per playlist)

Outputs:
  data/videos_enriched.json        - the single file the website consumes
  data/playlists.json              - playlists with real member counts

Categorisation scores keywords found in the title (weight 3), tags (2) and
description (1), then keeps up to MAX_CATEGORIES labels above MIN_SCORE.

Usage: python scripts/build_dataset.py
"""

import json
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CACHE_DIR = DATA_DIR / "metadata_cache"
PL_CACHE = DATA_DIR / "playlist_cache"

CHANNEL_ID = "UCnB493fAJ45tqTfhzdVq8Lg"
MIN_SCORE = 3
MAX_CATEGORIES = 3

CATEGORY_KEYWORDS = {
    "Karma & Mahapaap": [
        "karma", "karmas", "karmic", "mahapaap", "paap", "punya", "pitru", "ancestor",
        "ancestors", "runanubandha", "artha sutra", "debt", "curse", "shraap", "rin",
    ],
    "Health, Longevity & Immortality": [
        "health", "heal", "healing", "healed", "longevity", "immortal", "immortality",
        "diabetes", "arthritis", "eye", "eyes", "spine", "kidney", "inflammation",
        "dhanvantari", "deeksha", "disease", "diseases", "mental health", "pain", "body",
        "weight", "eat", "food", "diet", "sleep", "ayurveda", "vata", "pitta", "kapha",
        "immunity", "liver", "heart", "cancer", "thyroid", "hair", "skin", "teeth",
        "fasting", "water", "sick", "illness", "cure", "remedy", "medicine", "hospital",
    ],
    "Mind Mastery & Daily Life": [
        "mind", "senses", "focus", "concentration", "time management", "happiness",
        "happy", "vibration", "vibrations", "intention", "intentions", "drama", "grace",
        "shavasana", "succeed", "success", "successful", "yama", "energy", "mistake",
        "mistakes", "negative", "overthinking", "anxiety", "fear", "anger", "stress",
        "emotion", "emotions", "thought", "thoughts", "brain", "memory", "discipline",
        "habit", "habits", "procrastination", "confidence", "jealousy", "comparison",
        "overwhelm", "charisma", "negative self", "self talk", "inner peace", "peace",
        "panic", "conscience", "core values", "values", "past", "self worth",
        "self-worth", "सफलता", "पीड़ा", "भय", "चिंता", "डर", "क्रोध", "शान्ति", "शांति",
    ],
    "Practical Techniques": [
        "mantra", "mantras", "gayatri", "mrityunjaya", "mahamrityunjaya", "hanuman",
        "mudra", "mudras", "breathing", "pranayama", "yogvyayam", "sadhana", "yagna",
        "yajna", "havan", "yoga", "kriya", "bandha", "dhyan", "meditation", "meditate",
        "chant", "chanting", "japa", "tarak", "asana", "surya namaskar", "pore breathing",
        "प्राणायाम", "क्रिया", "मुद्रा", "मंत्र", "साधना", "योग", "breathwork", "नृसिंह",
    ],
    "Challenges & Structured Practices": [
        "hard challenge", "challenge", "sculpt", "5 days", "21 days", "routine", "otgs",
        "plan for success", "structured",
    ],
    "Relationships, Masculinity & Society": [
        "relationship", "relationships", "abuse", "women", "woman", "men", "masculinity",
        "sexually", "sex", "ex files", "ex ", "ego", "trust", "trustful", "marriage",
        "partner", "cheating", "cheat", "love", "friendship", "friend", "family",
        "parenting", "children", "society", "youth", "yuv", "respect", "communication",
        "divorce", "wife", "husband", "dating",
    ],
    "Bhairav Baba & Lineage": [
        "bhairav", "babaji", "mahavatar", "siddha", "siddhas", "gurukul", "nath", "natha",
        "aghora", "aghori", "nath sampradaya", "lineage", "diksha", "destiny", "shiva",
        "shakti", "devi", "kali", "durga", "mahalakshmi", "lakshmi", "ganesh", "temple",
        "akhada", "parampara", "avatar", "peetham", "shankaracharya", "gorakhnath",
        "spiritual guru", "tantra", "black magic", "spirits", "possession",
    ],
    "Dharma Upadesh & Philosophy": [
        "dharma", "dharm", "satya yug", "yuga", "truth", "new world", "purpose",
        "meaning of life", "conscious", "consciousness", "soul", "atma", "maya", "moksha",
        "liberation", "sin", "virtue", "moral", "ethics", "culture", "sanatan", "karma vs",
        "free will", "reincarnation", "rebirth", "afterlife", "death",
    ],
    "Scriptures & Teachings": [
        "bhagavad", "gita", "puran", "upanishad", "vedas", "vedic", "sutra", "ramayana",
        "mahabharat", "kalika", "patanjali", "shastra", "episode", "ep ",
    ],
    "Q&A, Live Sessions": [
        "q&a", "qna", "audience", "live", "questions", "answers", "spiritual clarity",
    ],
    "Daily Practices & Healing": [
        "daily yoga", "breathing routine", "healing essentials", "morning routine",
        "daily practice", "everyday practice",
    ],
}

# Lines that are pure promotion/hashtags add nothing to a description excerpt.
BOILERPLATE_LINE = re.compile(
    r"(https?://|instagram|facebook|twitter|telegram|whatsapp|sign\s?up|learn more|"
    r"subscribe|follow us|follow me|join us|#\w+)",
    re.IGNORECASE,
)
HASHTAG_ONLY = re.compile(r"^[\s#\w]*#\w+[\s#\w]*$")

TITLE_SUFFIXES = [
    r"\s*[|\-–]\s*Guru Pashupati\s*(Ji)?\s*(Explains|Speaks|Reveals)?[^|]*$",
    r"\s*[|\-–]\s*Guru Pashupati\s*$",
]


def load_json_tolerant(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    start = text.find("{")
    if start < 0:
        raise ValueError(f"No JSON found in {path}")
    return json.loads(text[start:])


def clean_title(title: str) -> str:
    t = title.strip()
    for pat in TITLE_SUFFIXES:
        t2 = re.sub(pat, "", t, flags=re.IGNORECASE).strip()
        if t2:
            t = t2
            break
    return t.strip(" -|–")


def clean_description(desc: str, limit: int = 420) -> str:
    """Keep the actual teaching text, drop promo lines, links and hashtag rows."""
    kept = []
    for line in (desc or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if BOILERPLATE_LINE.search(line) or HASHTAG_ONLY.match(line):
            continue
        kept.append(line)
    text = " ".join(kept)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text[:limit].strip()


def detect_language(title: str, tags: list) -> str:
    if re.search(r"[\u0900-\u097F]", title):
        return "Hindi"
    if any("hindi" in (t or "").lower() for t in tags):
        return "Hindi"
    return "English"


CHANNEL_NAME_RE = re.compile(r"guru\s+pashupati(\s+ji)?", re.IGNORECASE)


def score_categories(title: str, tags: list, description: str):
    """Score categories on title (3), tags (2) and description (1).

    The channel's own name is stripped first: it appears in most titles and
    tags and would otherwise tag every video as lineage content.
    """
    title_l = CHANNEL_NAME_RE.sub(" ", title.lower())
    tag_l = CHANNEL_NAME_RE.sub(" ", " ".join(tags).lower())
    desc_l = CHANNEL_NAME_RE.sub(" ", description.lower())
    desc_l = desc_l.replace("trilokakhada", " ").replace("trilok akhada", " ")
    scored = []
    for cat, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if kw in title_l:
                score += 3
            if kw in tag_l:
                score += 2
            if kw in desc_l:
                score += 1
        if score >= MIN_SCORE:
            scored.append((score, cat))
    if not scored:
        return ["General / Other"]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [c for _, c in scored[:MAX_CATEGORIES]]


def fetch_playlist_members(playlist_id: str, title: str):
    """Return ordered list of video ids in a playlist, cached to disk."""
    PL_CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = PL_CACHE / f"{playlist_id}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))
    url = f"https://www.youtube.com/playlist?list={playlist_id}"
    try:
        proc = subprocess.run(
            ["yt-dlp", "--no-warnings", "--flat-playlist", "-J", url],
            capture_output=True, text=True, timeout=180,
        )
        text = proc.stdout
        start = text.find("{")
        if start < 0:
            raise RuntimeError("no json")
        data = json.loads(text[start:])
        entries = data.get("entries") or []
        ids = [e.get("id") for e in entries if e.get("id")]
        result = {"title": title, "ids": ids, "fetched_at": datetime.now().isoformat()}
    except Exception as e:
        print(f"  playlist fetch failed ({title}): {e}")
        result = {"title": title, "ids": [], "error": str(e)}
    cache_file.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.5)
    return result


def main():
    raw = load_json_tolerant(DATA_DIR / "channel_videos_raw.json")
    entries = raw.get("entries", [])
    print(f"Channel entries: {len(entries)}")

    # playlist metadata (id/title/count) from the existing export, then real membership
    pl_meta = []
    pl_file = DATA_DIR / "playlists.json"
    if pl_file.exists():
        pl_meta = json.loads(pl_file.read_text(encoding="utf-8")).get("playlists", [])

    membership = {}  # video_id -> [playlist titles]
    playlist_counts = {}
    for pl in pl_meta:
        members = fetch_playlist_members(pl["id"], pl["title"])
        ids = members.get("ids", [])
        playlist_counts[pl["title"]] = len(ids)
        for vid in ids:
            membership.setdefault(vid, []).append(pl["title"])
        print(f"  {pl['title']}: {len(ids)} videos")

    videos, unavailable = [], 0
    for e in entries:
        vid = e.get("id")
        if not vid:
            continue
        cache_file = CACHE_DIR / f"{vid}.json"
        meta = {}
        if cache_file.exists():
            meta = json.loads(cache_file.read_text(encoding="utf-8"))
        available = bool(meta)

        title = meta.get("title") or e.get("title") or ""
        display = clean_title(title)
        tags = [t for t in (meta.get("tags") or []) if t]
        desc = clean_description(meta.get("description") or "")

        duration_seconds = meta.get("duration") or (int(e["duration"]) if e.get("duration") else None)
        if isinstance(duration_seconds, float):
            duration_seconds = int(duration_seconds)
        duration_string = None
        if duration_seconds:
            h, rem = divmod(int(duration_seconds), 3600)
            m, s = divmod(rem, 60)
            duration_string = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

        upload_date = meta.get("upload_date")
        upload_iso = (
            f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}"
            if upload_date and len(upload_date) == 8
            else None
        )

        videos.append({
            "id": vid,
            "title": display,
            "title_raw": title,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            "duration_seconds": duration_seconds,
            "duration_string": duration_string,
            "upload_date": upload_iso,
            "view_count": meta.get("view_count"),
            "like_count": meta.get("like_count"),
            "description": desc,
            "tags": tags[:12],
            "language": detect_language(display, tags),
            "categories": score_categories(display, tags, desc),
            "playlists": membership.get(vid, []),
            "availability": "public" if available else "private_or_removed",
            "is_short": bool(duration_seconds and duration_seconds < 95),
            "has_transcript": (DATA_DIR / "transcripts" / f"{vid}.json").exists(),
        })
        if not available:
            unavailable += 1

    # newest first, so the site's default order is useful
    videos.sort(key=lambda v: (v["upload_date"] or "0000-00-00", v["view_count"] or 0), reverse=True)

    out = {
        "channel": "Guru Pashupati",
        "channel_id": CHANNEL_ID,
        "subscriber_count": raw.get("channel_follower_count") or 312000,
        "extracted_at": datetime.now().isoformat(),
        "total_videos": len(videos),
        "public_videos": len(videos) - unavailable,
        "unavailable_videos": unavailable,
        "with_transcript": sum(1 for v in videos if v["has_transcript"]),
        "videos": videos,
    }
    (DATA_DIR / "videos_enriched.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8"
    )

    playlists_out = {
        "channel": "Guru Pashupati",
        "extracted_at": datetime.now().isoformat(),
        "total_playlists": len(pl_meta),
        "playlists": [
            {**pl, "video_count": playlist_counts.get(pl["title"], pl.get("video_count"))}
            for pl in pl_meta
        ],
        "playlist_video_counts": playlist_counts,
    }
    (DATA_DIR / "playlists.json").write_text(
        json.dumps(playlists_out, indent=1, ensure_ascii=False), encoding="utf-8"
    )

    # stats
    cats, langs = {}, {}
    for v in videos:
        for c in v["categories"]:
            cats[c] = cats.get(c, 0) + 1
        langs[v["language"]] = langs.get(v["language"], 0) + 1
    print(f"\nvideos={len(videos)} public={len(videos)-unavailable} unavailable={unavailable}")
    print("categories:", dict(sorted(cats.items(), key=lambda x: -x[1])))
    print("languages:", langs)
    print("with date:", sum(1 for v in videos if v["upload_date"]),
          "with views:", sum(1 for v in videos if v["view_count"] is not None),
          "in playlist:", sum(1 for v in videos if v["playlists"]),
          "with transcript:", sum(1 for v in videos if v["has_transcript"]))


if __name__ == "__main__":
    main()

# Provenance: what came from the Dell Latitude program

Two independent bodies of work now feed this hub.

1. **This machine (MacMini / `site/`)** — yt-dlp harvest of the official channel: 215 videos with
   views, descriptions, tags, categories and 208 cleaned transcripts.
2. **Dell Latitude (`~/Documents`)** — the Trilok Akhada AI Research Center programme: a 647-row
   source library (TRI-2 discovery), an evidence-graded verification pass (TRI-3), a social-media
   library (TRI-5, 159 rows, not imported), a 10-item transcription pilot with QA (TRI-6/7), and a
   project brief.

The Dell program indexed 624 YouTube recordings (official channel, Hindi channel, third-party
appearances, secondary clips) — 3× what this hub had — so its catalogue is now the spine, and the
local harvest supplies the transcript and metadata detail for the 215 videos we have both.

## How the import works

```bash
python3 scripts/import_source_library.py   # → data/source_library.json (647 rows)
python3 scripts/build_catalogue.py         # → data/catalogue.json (merged, 648 records)
```

`import_source_library.py` parses the markdown tables (14 columns, `\|` escapes) and **fails
loudly** on a wrong column count or a gap in the SL id sequence, so a truncated copy of the library
cannot pass silently. `build_catalogue.py` merges by YouTube id, keeps the local record's richer
fields where both exist, and flags any video that is in the local dataset but absent from the
library (`library_missing`) instead of dropping it. Right now that is one record, which is expected
drift after a channel change.

## What the numbers mean

| Section | Rows | Meaning |
|---|---|---|
| official | 451 | public items on @gurupashupati — talks, Shorts, live streams |
| official_hi | 37 | the Hindi channel @TrilokAkhada |
| third_party | 69 | interviews, podcasts, masterclasses, stage talks on other channels |
| secondary | 68 | clips, Shorts, promos, re-edits, re-uploads |
| platform | 23 | websites, social profiles, non-YouTube items |

Every row carries an evidence grade (A–D) from the TRI-3 verification pass. The grades record how
firmly an item is tied to Guru Pashupati, not content quality; D means unverified, and the row says
so on its own page.

## Deliberate gaps

- **159 social rows (SL-648–806)** exist in the Dell's TRI-5 social library and are not imported.
  They were compiled but not graded, and they are profiles/posts rather than recordings — they need
  the TRI-3 rules applied first.
- **The pilot's 10 Sarvam transcripts** are not imported. They live inside the Paperclip run logs,
  not as files; extracting them is a separate job and they cover recordings already transcribed here
  from captions.
- **Speaker attribution** for the pilot's interviews is flagged as unreliable in the Dell's own QA.
  Nothing from that pilot is presented here as authoritative.
- **Doctrine extraction** has not started, by decision. This hub catalogues and transcribes; it does
  not interpret.

## Carried-over findings that change how we work

The pilot's QA report is the most useful artifact of the Dell program, because it tells us where
machine transcription fails:

- interview speaker attribution (most flagged segments),
- Sanskrit / mantra recitation (inconsistent, sometimes truncated — human review mandatory),
- unreliable language tags in source metadata (must be listened to, not trusted).

These are recorded on `/sources` in the app so a reader knows what the machine text is worth.

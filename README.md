# Guru Pashupati Research Hub

Private, authenticated research workspace covering **648 catalogued records** — 625 YouTube
recordings (official channel, Hindi channel, third-party interviews, clips) of which 215 are fully
harvested and 208 carry cleaned transcripts (422k words) — plus per-user notes, bookmarks and
curation. Two layers feed it: the TRI-2 source library compiled on the Dell Latitude, and the local
yt-dlp harvest. See `docs/provenance.md` for exactly what came from where.

- **App**: `site/` — Astro SSR on Cloudflare Pages (worker) + Tailwind
- **Data**: `data/` — dataset, transcripts, caches (imported at build time, never served as files)
- **Auth**: in-app accounts (email + password), four roles, D1-backed sessions
- **Database**: Cloudflare D1 `guru-pashupati-hub` (users, sessions, invites, notes, bookmarks, audit)
- **Scripts**: `scripts/` — ingest → metadata → transcripts → dataset

Nothing is public: middleware gates every route, the dataset is served only through an
authenticated API, and no page or JSON asset is reachable without a session.

## Quick start

```bash
cd site
npm install
npm run db:migrate:local     # create the local D1 schema
npm run dev                  # http://localhost:4321 -> redirects to /setup on first run
```

First visit to `/setup` creates the owner account (only works while the database has no
users). After that, everyone joins through an invite link from `/admin/users`.

Build and deploy (needs `wrangler login`):

```bash
cd site
npm run deploy               # astro build + wrangler pages deploy (bindings from wrangler.toml)
```

## Data pipeline

Three steps, all resumable and cached:

```bash
python3 scripts/ingest_youtube.py --playlists   # channel + playlist index -> data/channel_videos_raw.json
python3 scripts/fetch_metadata.py               # per-video metadata -> data/metadata_cache/<id>.json
python3 scripts/fetch_transcripts.py            # auto-captions -> data/transcripts/raw/<id>.<lang>.json3
python3 scripts/build_transcripts.py            # -> data/transcripts/<id>.json (timestamped segments)
python3 scripts/build_dataset.py                # -> data/videos_enriched.json + data/playlists.json
```

Caption coverage: **208 / 215 videos, 422,013 words** (18 Hindi talks transcribed from their
own `hi-orig` track, the rest from `en-orig`). Seven remain without a transcript: two have no
caption tracks at all, five serve HTTP 429 for every caption request because YouTube wants a
PO token for those tracks. `fetch_transcripts.py` is resumable and classifies each video
(`ok` / `none` / `failed` in `data/transcripts/status.json`), so re-running picks up anything
that was throttled. Note that requesting a *translated* track (e.g. `en` on a Hindi talk) is
what triggers 429 — always request the original track first.

Then `cd site && npm run build` — the dataset and transcripts are imported at build time
and bundled into the worker; nothing is copied into `public/`.

Caches mean a rebuild only fetches what is new. `metadata_cache/` is committed so the
dataset can be rebuilt offline; `playlist_cache/` stores playlist membership.

### Dataset fields (per video)

`id, title, url, thumbnail, duration_seconds, duration_string, upload_date, view_count,
like_count, description, tags, language, categories[], playlists[], availability, is_short,
has_transcript`

### Catalogue layer (imported work)

The 647-row source library from the Dell Latitude program is imported and merged with the harvest:

```bash
python3 scripts/import_source_library.py   # markdown → data/source_library.json (fails on id gaps)
python3 scripts/build_catalogue.py         # → data/catalogue.json (648 records, merged)
```

Catalogue fields: `id, sl_id, title, url, platform, channel, section, kind, ps, evidence,
published, duration_seconds, language, topics, captions, has_transcript, thumb, views, categories`.
`section` ∈ official / official_hi / third_party / secondary / platform; `evidence` is the A–D
attribution grade from the verification pass. `data/catalogue.json` is what `/api/videos` serves,
so the grid covers every catalogued recording, while per-talk pages use the richer harvest where it
exists and fall back to a catalogue-only view where it does not.

## Categorization

Keyword scoring in `scripts/build_dataset.py`: title match = 3 points, tags = 2,
description = 1; up to 3 labels above 3 points. The channel's own name and boilerplate
links are stripped before scoring so they don't tag everything as lineage content.
Taxonomy rationale: `docs/taxonomy.md`. Around 20% of videos remain "General / Other" —
those need manual review, not more keywords.

## Artifacts and where they surface

| Artifact | Contents | Shown on the site as |
|---|---|---|
| `data/channel_videos_raw.json` | yt-dlp channel dump: id, title, duration, thumbnail | source of truth for the catalogue |
| `data/metadata_cache/<id>.json` | per-video date, views, likes, tags, full description | detail page "At a glance", tag chips, description block |
| `data/transcripts/raw/<id>.<lang>.json3` | raw YouTube captions (not committed, re-fetchable) | input for the transcript builder |
| `data/transcripts/<id>.json` | cleaned timestamped transcript (`t` seconds + text) | detail page transcript panel, in-page phrase search, timestamp deep links |
| `data/transcripts_index.json` | `[id, full text]` pairs | offline search tooling (not shipped — 2 MB+) |
| `data/playlists.json` + `playlist_cache/` | official playlists and membership | `/playlists/` page, playlist chips, playlist filter |
| `data/videos_enriched.json` | the merged dataset (215 records) | transcript panel, views, category pages |
| `data/source_library.json` | 647 catalogued rows (TRI-2, evidence-graded) | imported by `build_catalogue.py` |
| `data/catalogue.json` | 648 records: library ∪ harvest | `/api/videos` → archive grid, `/v/<id>/`, `/sources` |
| `docs/taxonomy.md` | category keyword lists and rationale | category pages (`/c/<slug>/`) |
| `data/clickup_task_map.json` | video id → ClickUp task id | not displayed (internal curation mirror) |
| `site/dist/` | SSR worker bundle (dataset + transcripts inlined) | deployed to Cloudflare Pages |

## Routes

Everything below requires a session except `/login`, `/setup`, `/invite/<token>` and static
assets.

| Route | Purpose | Who |
|---|---|---|
| `/` | filterable archive grid (search, categories, playlists, language, transcript-only) | any member |
| `/v/<videoId>/` | a talk: metadata, description, tags, transcript with timestamps, **research notes**, bookmark, related | any member |
| `/c/<category-slug>/` | talks in one theme | any member |
| `/playlists/` | official playlists + theme buckets | any member |
| `/notes` | all your notes across talks | any member |
| `/account` | profile, change password, revoke other sessions | any member |
| `/admin/users` | accounts, roles, invites, disable/enable | owner |
| `/admin/audit` | append-only audit trail | editor, owner |
| `/sources` | provenance: evidence grades, verification, transcript caveats | any member |
| `/api/videos` | authenticated catalogue JSON for the grid | any member |
| `/api/notes`, `/api/bookmarks`, `/api/account` | per-user writes | any member |
| `/api/admin/users`, `/api/invite/<token>` | access management | owner / invite holder |

Deep links on the grid: `/?cat=Karma%20%26%20Mahapaap&pl=Heal%20Your%20Karmas&q=mantra&lang=Hindi&sort=views`.

## Authentication and roles

| Role | Can do |
|---|---|
| **owner** | everything: users, invites, roles, settings, all curation |
| **editor** | taxonomy, all shared curation, audit log |
| **contributor** | shared collections, video tags, own notes |
| **viewer** | read the archive, own notes and bookmarks |

Permissions live in `site/src/lib/rbac.ts` as a matrix (`can(role, permission)`), and are
checked server-side in `/admin/*` pages and every `/api/*` write. UI hiding is cosmetic only.

- **Sign-up is closed.** Accounts are created by an invite link the owner generates at
  `/admin/users` (72-hour expiry, single use, also serves as a password reset for an
  existing email). No email is sent — the owner copies the link.
- **First run**: `/setup` creates the owner account and only works while `users` is empty.
- **Passwords**: PBKDF2-HMAC-SHA256, 100k iterations, 16-byte random salt, stored as
  `pbkdf2$<iter>$<salt>$<hash>`. 12-character minimum with a letters + number/symbol rule.
  Iterations are capped by the Workers CPU budget; raise them only after checking latency.
- **Sessions**: 32-byte random token, stored only as a SHA-256 hash, HttpOnly + SameSite=Lax
  + Secure cookie, 30-day expiry, pruned on login. Changing a password kills all other
  sessions; disabling a user kills theirs immediately.
- **Rate limiting**: 8 failed logins per 10 minutes per IP+email (`login_attempts`).
- **CSRF**: SameSite cookie plus an origin check on every non-GET request.
- **Headers**: CSP, `X-Frame-Options: DENY`, HSTS, `nosniff`, Referrer-Policy, Permissions-Policy.
- **Audit**: logins (success, failure, rate-limited, disabled), invite create/revoke, role
  changes, enable/disable, password change/reset, note and bookmark writes.

Nothing is served without a session: middleware redirects pages to `/login?next=…` and
answers API calls with 401. The dataset is not a static file — the grid reads it from
`/api/videos`.

## Database

Cloudflare D1 `guru-pashupati-hub` (id `3b8a9c82-4eb3-43c3-8e48-546c6cbbd25e`), schema in
`migrations/0001_init.sql`.

```bash
cd site
npm run db:migrate:local     # local miniflare database
npm run db:migrate:remote     # production
```

Tables: `users`, `sessions`, `invites`, `notes`, `bookmarks`, `video_tags`, `audit_log`,
`login_attempts`. The binding is declared in `site/wrangler.toml` and applied to the Pages
project on every `wrangler pages deploy` (that is why the deploy script runs from `site/`).

## Deploy

**Live: https://guru-pashupati-archive.pages.dev** — Cloudflare Pages, direct upload, SSR
worker plus D1 binding.

```bash
cd site && npm run deploy      # astro build, then wrangler pages deploy with wrangler.toml
```

`site/wrangler.toml` sets `pages_build_output_dir = "dist"`, `compatibility_flags =
["nodejs_compat"]` and the `DB` D1 binding, so bindings travel with the deploy. The project
was created by direct upload and cannot be switched to Cloudflare's Git integration.

Automatic deploys (`.github/workflows/deploy.yml`) run on push to `main` and skip
themselves unless `CLOUDFLARE_API_TOKEN` (Pages:Edit) and `CLOUDFLARE_ACCOUNT_ID` secrets
exist:

```bash
gh secret set CLOUDFLARE_ACCOUNT_ID --body c8707b9c81b3c0c2f0ca331de76f8c6f
gh secret set CLOUDFLARE_API_TOKEN   # paste a token with "Cloudflare Pages: Edit"
```

GitHub Pages is not used. The old static site was deleted (its URL 404s) because it
published the archive without authentication.

## Legacy

- `scripts/enrich_data.py` — superseded by `build_dataset.py` (kept as a shim).
- `scripts/setup_clickup.py`, `scripts/sync_to_clickup.py`, `data/clickup_task_map.json`
  — optional ClickUp mirror of the archive; not part of the site path.

  **ClickUp mirror status:** all 215 videos exist as tasks (230 total, including 14 for
  videos since removed from the channel), matched by the `Official Video ID` field and
  stored in `clickup_task_map.json`. Custom-field values are only populated on ~68 of them:
  the workspace has hit ClickUp's "custom field usages" plan limit, after which the API
  accepts writes and returns 200 while discarding them (ECODE `FIELD_033`). The sync script
  now detects that by reading back the first task and aborts with an explanation instead of
  reporting a fake success. Re-run it (idempotent) after upgrading the plan or when the
  quota resets. Titles, descriptions, URLs and video IDs are written everywhere.

- `data/videos.tsv`, `data/videos.json`, `data/video_archive.md` — earlier exports,
  kept for reference. `videos.tsv` has an extra channel column that the old parser
  mis-read; do not reuse it.
- `site-prototype-backup/` — pre-Astro prototype.

See `PROJECT_BRIEF.md` for original scope.

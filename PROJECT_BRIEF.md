# Guru Pashupati YouTube Repository Project Brief

**Project Name:** Guru Pashupati YouTube Central Repository  
**Working Directory:** `~/projects/guru-pashupati-youtube-repo`  
**Date:** 2026-08-19  
|**Status:** Phase 1 in Progress (autonomous execution started 2026-08-19)  
| **Last Updated:** See README.md for current artifacts and next steps  |
**Owner:** Shefeeque Abdul Rahman  

## Executive Summary

Build a centralized, searchable, well-organized repository of **all YouTube video links** (and related metadata) featuring or created by **Guru Pashupati** (Parampara Adhikari of Trilok Akhada).

The official English channel (@gurupashupati) currently has ~311K–312K subscribers and ~445 videos. Content spans practical dharma teachings, mantras, mudras, karma work, health/longevity, mind mastery, challenges, interviews/podcasts, and lineage explanations. There is also a Hindi channel and frequent appearances on other podcasts.

This project will:
- Aggregate content from the official channel, playlists, guest appearances, and social shares.
- Provide rich categorization, search, and curation tools.
- Preserve links and metadata for long-term access.
- Support community contribution and personal study.

**New Addition (per this brief):** Full synchronization of repository contents to **ClickUp** via public APIs. ClickUp will serve as a live project management + structured data layer (tasks as video records with rich custom fields), enabling task-based curation workflows, two-way updates, views, automations, and collaboration.

## Goals & Objectives

- Create the single best discoverable hub for Guru Pashupati’s video teachings.
- Enable easy filtering, searching, and sequencing of content (e.g., “karma removal series”, “beginner practices”, “immortality/longevity”).
- Support ongoing maintenance (new videos, corrections, transcripts/summaries).
- Provide value to practitioners while driving traffic back to official sources (trilokakhada.com, paid Dharm Upadesh, etc.).
- Use ClickUp as both a **curation workspace** and **structured database** for the repository contents.
- Keep the system simple to start, then scale with automation and a public-facing site.

## Scope

### In Scope (MVP + Extensions)
- Collection and metadata storage of YouTube links (official channel + external podcasts/interviews).
- Categorization and tagging system.
- Basic web presence or exportable views (static site, Notion, or full app).
- ClickUp synchronization (create/update tasks from repo data and vice-versa).
- Manual + semi-automated ingestion (YouTube Data API or yt-dlp + scripts).
- Preservation of playlists, descriptions, view counts, dates.
- User/community contribution mechanism (submissions form).

### Out of Scope (Initial)
- Hosting full video files or full transcripts (links + fair-use summaries only).
- Paid subscription features.
- Mobile apps (start with responsive web).
- Advanced AI summarization in Phase 1.

## Core Features

1. **Centralized Link Database**
   - Video URL, title, upload date, view count, duration, channel/source.
   - Playlist membership.
   - Rich descriptions/excerpts.

2. **Categorization & Search**
   - Hierarchical or tag-based categories (see suggested taxonomy below).
   - Full-text search + filters (date, popularity, language, official vs external).
   - Curated collections and recommended learning paths.

3. **ClickUp Synchronization (Key New Module)**
   - Each video record syncs to a ClickUp **Task**.
   - Rich **Custom Fields** for all metadata.
   - Support for two-way sync (repo ↔ ClickUp).
   - Use of ClickUp Views, Automations, and Webhooks for workflows.
   - Curation tasks (e.g., “Verify metadata”, “Add summary”, “Categorize”, “Flag for transcript”).

4. **Ingestion & Maintenance**
   - Official channel playlist mirroring.
   - Detection of new videos (polling or webhooks where possible).
   - External content discovery (podcast appearances).
   - Bulk import tools.

5. **Public / Shareable Output**
   - Searchable index (website, exported Markdown, or shared ClickUp view).
   - Export options (CSV, JSON, Markdown).
   - Optional embed players and thumbnail galleries.

6. **Community & Contribution**
   - Submission form for new links.
   - Moderation queue.
   - (Future) Comments or ratings linked to entries.

## Suggested Content Taxonomy (Tags / Custom Fields)

- **Lineage & Philosophy**
- **Practical Techniques** (mantras, mudras, yagna, sadhana)
- **Karma & Mahapaap**
- **Health, Longevity & Immortality**
- **Mind Mastery & Daily Life** (focus, time management, senses)
- **Challenges & Structured Practices** (20 HARD Challenge, etc.)
- **Relationships, Masculinity & Society**
- **Q&A, Live Sessions & Dharma Upadesh**
- **Interviews & Podcasts** (external)
- **Hindi Content**
- **Official Playlists** (mirrored collections)

Additional flags: Official vs External, Language, Popularity Tier, Has Transcript/Summary.

## ClickUp Integration Details (New Section)

### Why ClickUp?
- Excellent for structured data via **Custom Fields**.
- Built-in task workflows, automations, views (Table, Board, List, Calendar), and webhooks.
- Good for personal + potential small-team curation.
- Can serve as the “source of truth” for metadata while the repo website pulls from it (or vice versa).

### Recommended ClickUp Hierarchy
- **Workspace**: Your main or a dedicated one.
- **Space**: `Guru Pashupati Archive` (or `Spiritual Archives`).
- **Folder**: `YouTube Repository` (or per language/phase).
- **List**: 
  - `All Videos` (master list — recommended)
  - Optional additional lists: `Official Channel`, `Podcasts & Interviews`, `Needs Review`, `High Priority Teachings`.
- **Tasks**: One task per video. Task name = Video Title. Description can hold excerpt or notes.

### Custom Fields (Core Set)
Create these in the List(s):

| Field Name              | Type          | Purpose                              | Example Value          |
|-------------------------|---------------|--------------------------------------|------------------------|
| YouTube URL             | URL           | Direct link                          | https://youtu.be/...   |
| Upload Date             | Date          | Sorting & timelines                  | 2024-12-28             |
| View Count              | Number        | Popularity sorting                   | 889100                 |
| Duration (min)          | Number        | Quick filtering                      | 31                     |
| Language                | Dropdown      | English / Hindi / Bilingual          | English                |
| Source                  | Dropdown      | Official / External Podcast          | Official               |
| Categories / Tags       | Labels        | Multi-select taxonomy                | Karma, Mantras         |
| Playlist                | Text or Labels| Official playlist(s)                 | Heal Your Karmas       |
| Official Video ID       | Short Text    | Unique identifier                    | vYSGVSXP530            |
| Has Transcript/Summary  | Checkbox      | Curation status                      | Yes                    |
| Curation Status         | Dropdown      | To Do / In Progress / Done / Needs Review | Done              |
| Notes / Excerpt         | Long Text     | Key teachings or description         | ...                    |

Additional optional fields: Thumbnail URL, Related Videos (Task Relationship), Difficulty Level, etc.

### Sync Architecture Options
1. **One-way (Repo → ClickUp)**: Scripts pull from YouTube / local DB and create/update ClickUp tasks.
2. **Two-way (Recommended for flexibility)**:
   - Repo database (JSON, SQLite, Postgres, or Airtable/Supabase) as primary.
   - ClickUp webhooks notify when tasks change → update repo.
   - Periodic sync script reconciles differences.
3. **ClickUp as Primary**: Manage curation inside ClickUp; scripts export tasks to the public repo/site.

### API Usage Patterns
- **Authentication**: Personal API Token (generate in ClickUp → Settings → Apps → API Token). Send as `Authorization: <token>` header. No Bearer prefix.
- **Base URL**: `https://api.clickup.com/api/v2`
- **Key Endpoints**:
  - `GET /team` → list workspaces.
  - `GET /space/{space_id}/folder` and List endpoints.
  - `POST /list/{list_id}/task` → create video task.
  - `PUT /task/{task_id}` and `POST /task/{task_id}/field/{field_id}` → update metadata/custom fields.
  - `GET /list/{list_id}/task` (with filters) → pull data.
  - Webhook endpoints for real-time events.
- **Rate Limits**: 100 requests per minute per token (Free/Business plans). Respect `X-RateLimit-*` headers and implement backoff/retry. Batch where possible.
- **Custom Field Management**: Use `GET /list/{list_id}/field` to discover field IDs, then `POST /task/{task_id}/field/{field_id}` to set values.
- **Implementation Language**: Python (requests or httpx) is simplest. Consider `clickup-api` community wrappers if stable.

### Sync Script Responsibilities (Future)
- Map video record → ClickUp task payload.
- Idempotency (use video ID or URL as unique key; check existing tasks first).
- Handle updates (views change, new categories).
- Webhook receiver for task changes in ClickUp.
- Logging and error handling (especially rate limits).
- Optional: Store ClickUp Task ID back in the repo record.

### Example Use Cases in ClickUp
- Table view filtered by “Curation Status = To Do”.
- Board view by Category.
- Calendar view by Upload Date.
- Automations: When “Curation Status” changes to Done → notify or update another list.
- Dashboards showing progress on backlog of un-categorized videos.

## Tech Stack Options

**Lightweight / MVP**
- Google Sheets or Airtable/Notion as initial database.
- Python scripts for ingestion + ClickUp sync.
- Static site (MkDocs, Docusaurus, or Astro) or public Notion page.
- GitHub for version control of data exports.

**Recommended Scalable Stack**
- Python backend (FastAPI or simple scripts) + yt-dlp / YouTube Data API.
- Database: SQLite (start) → Postgres/Supabase.
- Frontend: Next.js or Astro static site with search (Fuse.js or server-side).
- ClickUp sync module (separate Python package or scripts).
- Storage: Local + optional S3-compatible bucket (you already reference “pashupati-archive”).
- Deployment: Vercel/Netlify (site) + GitHub Actions for scheduled syncs.

**Optional Additions**
- Meilisearch or Typesense for fast search.
- Whisper for optional local transcript generation.
- Discord/Telegram bot integration (you have a #guru-pashupathi channel).

## Updated Phased Implementation Plan

### Phase 1: Foundation & Manual Collection (1–2 weeks)
- Set up project repo and folder structure.
- Manually collect top 100+ videos + playlists from official channel.
- Define full taxonomy and metadata schema.
- Create initial Google Sheet / JSON / SQLite with data.
- Set up ClickUp Space/List + all recommended Custom Fields.
- Write first sync script (one-way: import existing videos as ClickUp tasks).
- Basic documentation and sample exports.

### Phase 2: Automation & ClickUp Two-Way Sync (2–4 weeks)
- Implement YouTube ingestion script (official channel + playlists).
- Full ClickUp sync module (create + update + handle custom fields).
- Add webhook support (ClickUp → repo).
- Add search/filter prototype (local script or simple web page).
- External content discovery (podcast appearances).
- Rate-limit safe batching and error handling.
- Initial public static site or enhanced Notion/Sheet export.

### Phase 3: Public Site + Curation Workflows (Ongoing)
- Full searchable website with embeds.
- User submission form + moderation.
- Curated collections and learning paths.
- Advanced ClickUp automations and dashboards.
- Transcript/summary ingestion (manual or tool-assisted).
- Analytics (popular topics, gaps).

### Phase 4: Advanced Features
- Semantic search / AI-assisted categorization.
- Mobile experience / PWA.
- Community features.
- Integration with trilokakhada.com or other official resources (where appropriate).

## Project Structure (Initial)

```
guru-pashupati-youtube-repo/
├── PROJECT_BRIEF.md
├── README.md
├── data/
│   ├── videos.json
│   └── playlists.json
├── scripts/
│   ├── ingest_youtube.py
│   ├── sync_to_clickup.py
│   └── utils/
├── docs/
│   └── taxonomy.md
├── site/                 # (future static site)
└── .env.example
```

## Risks & Considerations

- **Rate Limits & API Stability**: Implement robust retry/backoff. Monitor usage.
- **Data Freshness**: View counts change; decide on sync frequency.
- **Copyright & Ethics**: Links and metadata only. Clearly attribute official sources. Note community discussions (Reddit) for balance if relevant.
- **Lineage Claims**: Present information as stated by the source.
- **Maintenance Burden**: Start small. Automate early.
- **Authentication**: Never commit personal ClickUp tokens. Use `.env` and `.gitignore`.
- **Scope Creep**: Prioritize links + metadata + ClickUp sync before building a complex website.

## Next Steps & Review Questions

1. Review this brief and confirm scope, ClickUp hierarchy, and custom fields.
2. Share your ClickUp Workspace ID / Space / List preferences (or token scope).
3. Decide primary data store for the repo (JSON/SQLite first, or ClickUp as primary?).
4. Any specific videos/playlists or categories to prioritize in Phase 1?
5. Preferred tech stack constraints (Python only? Willing to use Next.js later?).
6. Integration with existing tools (Discord #guru-pashupathi channel, pashupati-archive bucket, etc.)?

## Resources

- Official Channel: https://www.youtube.com/@gurupashupati (or channel ID UCnB493fAJ45tqTfhzdVq8Lg)
- Website: https://trilokakhada.com/
- ClickUp API Docs: https://developer.clickup.com/
- YouTube Data API (for automation): Requires API key.
- yt-dlp: Excellent for metadata extraction.

---

**Please review and provide feedback.** Once approved, we can:
- Set up the folder structure + initial data files.
- Create the ClickUp space/list (or provide instructions).
- Begin Phase 1 collection and first sync script.

This document will be updated as the project evolves.
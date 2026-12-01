# Guru Pashupati Content Taxonomy

**Source:** PROJECT_BRIEF.md + autonomous enrichment in `scripts/enrich_data.py`

## Primary Categories (Tags / Custom Fields)

| Category                        | Description                                                                 | Example Keywords (used in auto-categorization) |
|---------------------------------|-----------------------------------------------------------------------------|------------------------------------------------|
| **Karma & Mahapaap**           | Karma removal, pitru, ancestors, runanubandha, paap/punya, artha sutra     | karma, karmas, mahapaap, paap, punya, ancestors, pitru, artha sutra, runanubandha |
| **Health, Longevity & Immortality** | Healing, dhanvantari, specific conditions (diabetes, arthritis, eyes, spine, kidney), longevity practices, body care | health, heal, healing, longevity, immortal, diabetes, arthritis, eyes, spine, kidney, inflammation, dhanvantari, deeksha, disease, mental health, pain, body, weight, eat, food |
| **Mind Mastery & Daily Life**  | Focus, senses control, time management, happiness, vibrations, intentions, grace, shavasana, negative self-talk, yama | senses, mind, focus, time management, happiness, vibrations, intentions, drama, grace, shavasana, control your senses, succeed, yama, energy, fix in, mistakes, confused about, what to eat, negative self talk |
| **Practical Techniques**       | Mantras (Gayatri, Mrityunjaya, Hanuman, Tarak), mudras, breathing, yogvyayam, pore breathing, sadhana, yagna, yoga | mantra, gayatri, mrityunjaya, hanuman, mudra, breathing, yogvyayam, pore breathing, sadhana, yagna, yoga, tarak mantra |
| **Challenges & Structured Practices** | The HARD Challenge, 5-day practices, sculpting routines, structured sadhana | hard challenge, challenge, sculpt, 5 days |
| **Relationships, Masculinity & Society** | Relationships, masculinity, ego, trust, abuse, society, youth/yuv, men/women dynamics | relationship, abuse, women, men, masculinity, sexually, ex files, ego, trustful, relations, society, youth, yuv |
| **Bhairav Baba & Lineage**     | Bhairav, Babaji, Mahavatar, Siddhas, Gurukul, Nath, Aghora, Pashupati, Trilok, destiny, lineage explanations | bhairav, babaji, mahavatar, siddha, siddhas, gurukul, pashupati, trilok, nath, aghora, lineage, destiny |
| **Dharma Upadesh & Philosophy**| Core dharma teachings, Satya Yug, truth, new world, purpose, happy in the new world | dharm, dharma, upadesh, satya yug, yuga, truth, new world, purpose, happy in the new |
| **Q&A, Live Sessions**         | Audience questions, live sessions, Dharma Upadesh Q&A                     | q&a, audience, qna, live |
| **Scriptures & Teachings**     | Bhagavad Gita references, EP (episodes), specific scripture discussions    | bhagavad, gita, ep  |
| **Daily Practices & Healing**  | Daily yoga routines, breathing essentials, healing protocols              | daily yoga, breathing routine, healing essentials |

**Fallback:** "General / Other" when no strong keyword match.

## Additional Metadata Flags (Recommended ClickUp Custom Fields)

- **Language**: English / Hindi / Bilingual
- **Source**: Official / External Podcast
- **Has Transcript/Summary**: Checkbox
- **Curation Status**: Dropdown (To Do / In Progress / Done / Needs Review / Verified)
- **Official Video ID**: Short Text (YouTube video ID for uniqueness)
- **Playlist**: Labels or Text (can be multi)
- **Duration (min)**: Number
- **View Count**: Number
- **Upload Date**: Date
- **YouTube URL**: URL
- **Notes / Excerpt**: Long Text

## Hierarchical / Playlist-Based Organization

Official playlists serve as natural collections:

- Dharm Upadesh
- Bhairav Baba
- Heal Your Karmas
- Audience QnA 2024
- The HARD Challenge
- Must Watch
- And others (see `data/playlists.json`)

Future: Curated "Learning Paths" (e.g., Beginner Sadhana, Karma Series, Longevity Practices) can be defined in docs or as separate ClickUp lists / custom fields.

## Usage

- Auto-categorization is implemented in `enrich_data.py` using keyword matching on titles.
- Can be refined with:
  - Better NLP / description scanning
  - Manual overrides in enriched data
  - AI-assisted tagging (Phase 3+)
- In ClickUp: Use Labels for multi-category, or a "Categories" custom field.

## Next Improvements

- Expand keywords from full descriptions (once fetched)
- Add "Difficulty Level" (Beginner / Intermediate / Advanced)
- Tag specific mantras / deities
- Cross-reference with trilokakhada.com content

---

*Generated during Phase 1 execution. Update as taxonomy evolves.*
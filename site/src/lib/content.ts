import dataset from '../../../data/videos_enriched.json';
import catalogueData from '../../../data/catalogue.json';

/**
 * Content layer for the SSR build.
 *
 * Everything is imported at build time (Vite inlines the JSON) because the worker
 * has no filesystem at runtime. The dataset is ~200 KB and the transcripts ~2.5 MB,
 * which compresses comfortably inside the Workers bundle limit.
 */

export interface Segment {
  t: number;
  text: string;
}

export interface Transcript {
  id: string;
  lang: string;
  words: number;
  segments: Segment[];
}

export interface Video {
  id: string;
  title: string;
  title_raw: string;
  url: string;
  thumbnail: string;
  duration_seconds: number | null;
  duration_string: string | null;
  upload_date: string | null;
  view_count: number | null;
  like_count: number | null;
  description: string;
  tags: string[];
  language: string;
  categories: string[];
  playlists: string[];
  availability: string;
  is_short: boolean;
  has_transcript: boolean;
}

const ALL: Video[] = ((dataset as any).videos as Video[]).filter(
  (v) => (v.availability || 'public') === 'public',
);

const BY_ID = new Map(ALL.map((v) => [v.id, v]));

// Transcripts are pulled in eagerly — one bundle, no runtime reads.
const transcriptModules = import.meta.glob('../../../data/transcripts/*.json', {
  eager: true,
  import: 'default',
}) as Record<string, Transcript>;

const TRANSCRIPTS = new Map<string, Transcript>();
for (const [file, data] of Object.entries(transcriptModules)) {
  const id = file.split('/').pop()!.replace('.json', '');
  if (data?.segments) TRANSCRIPTS.set(id, data);
}

export function getVideos(): Video[] {
  return ALL;
}

export function getVideo(id: string): Video | undefined {
  return BY_ID.get(id);
}

export function getTranscript(id: string): Transcript | null {
  return TRANSCRIPTS.get(id) ?? null;
}

export function transcriptCount(): number {
  return TRANSCRIPTS.size;
}

/** Videos sharing the primary category, most viewed first. */
export function related(video: Video, limit = 6): Video[] {
  const primary = video.categories[0] || 'General / Other';
  const pool = ALL.filter((v) => v.id !== video.id && v.categories.includes(primary));
  pool.sort((a, b) => (b.view_count || 0) - (a.view_count || 0));
  const picked = pool.slice(0, limit);
  if (picked.length >= limit) return picked;
  const samePlaylist = video.playlists.length
    ? ALL.filter(
        (v) =>
          v.id !== video.id &&
          !picked.some((p) => p.id === v.id) &&
          v.playlists.some((p) => video.playlists.includes(p)),
      )
    : [];
  return [...picked, ...samePlaylist].slice(0, limit);
}

export function fmtViews(n: number | null): string {
  if (n == null) return '—';
  if (n >= 1e9) return (n / 1e9).toFixed(1).replace(/\.0$/, '') + 'B';
  if (n >= 1e6) return (n / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
  if (n >= 1e3) return (n / 1e3).toFixed(1).replace(/\.0$/, '') + 'K';
  return String(n);
}

export function fmtDate(d: string | null): string {
  if (!d) return 'unknown';
  const dt = new Date(d + 'T00:00:00');
  return isNaN(dt.getTime())
    ? 'unknown'
    : dt.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
}

export function fmtClock(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${m}:${String(s).padStart(2, '0')}`;
}

export function slugify(name: string): string {
  return name
    .toLowerCase()
    .replace(/&/g, 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');
}

export function categories(): string[] {
  const set = new Set<string>();
  for (const v of ALL) v.categories.forEach((c) => set.add(c));
  return [...set].sort();
}

export function videosInCategory(category: string): Video[] {
  return ALL.filter((v) => v.categories.includes(category)).sort((a, b) =>
    (b.upload_date || '').localeCompare(a.upload_date || ''),
  );
}

export function playlists(): { title: string; videos: Video[] }[] {
  const map = new Map<string, Video[]>();
  for (const v of ALL) {
    for (const pl of v.playlists) {
      if (!map.has(pl)) map.set(pl, []);
      map.get(pl)!.push(v);
    }
  }
  return [...map.entries()]
    .map(([title, videos]) => ({
      title,
      videos: videos.sort((a, b) => (b.view_count || 0) - (a.view_count || 0)),
    }))
    .sort((a, b) => b.videos.length - a.videos.length);
}

export const CAT_COLORS: Record<string, string> = {
  'Karma & Mahapaap': '#ef4444',
  'Health, Longevity & Immortality': '#f59e0b',
  'Mind Mastery & Daily Life': '#a78bfa',
  'Practical Techniques': '#10b981',
  'Challenges & Structured Practices': '#06b6d4',
  'Relationships, Masculinity & Society': '#a8a29e',
  'Bhairav Baba & Lineage': '#3b82f6',
  'Dharma Upadesh & Philosophy': '#f97316',
  'Q&A, Live Sessions': '#94a3b8',
  'Scriptures & Teachings': '#818cf8',
  'General / Other': '#71717a',
};

export const CATEGORY_BLURB: Record<string, string> = {
  'Karma & Mahapaap': 'Karma, ancestral debt, paap and punya — how actions bind, and the practices given to clear them.',
  'Health, Longevity & Immortality':
    'Healing protocols, disease-specific guidance, Ayurvedic constitution, longevity and immortality practices.',
  'Mind Mastery & Daily Life': 'Senses, focus, emotion, fear and habit — practical mind work for ordinary life.',
  'Practical Techniques': 'Mantras, mudras, pranayama, sadhana and yagna: the do-this-then-that instructions.',
  'Challenges & Structured Practices':
    'Timed, structured commitments — the HARD challenge and similar sequenced practices.',
  'Relationships, Masculinity & Society': 'Relationships, ego, trust, gender dynamics, family and the social field.',
  'Bhairav Baba & Lineage': 'Bhairav, Mahavatar Babaji, the Nath lineage, gurukul, Trilok Akhada and the parampara.',
  'Dharma Upadesh & Philosophy': 'Dharma, yuga, truth, purpose, death and rebirth — the doctrinal talks.',
  'Q&A, Live Sessions': 'Audience questions and live satsang recordings.',
  'Scriptures & Teachings': 'Bhagavad Gita, Puranas, Upanishads and other textual expositions.',
  'General / Other': 'Talks that did not match a theme strongly enough to be filed elsewhere.',
};


/* ------------------------------------------------------------------ *
 * Catalogue layer — the TRI-2 source library (imported from the Dell
 * Latitude program) merged with the local channel harvest by
 * scripts/build_catalogue.py. `Video` records above are the subset we
 * have actually transcribed; catalogue items are everything catalogued.
 * ------------------------------------------------------------------ */

export interface CatalogueItem {
  id: string;
  sl_id: string | null;
  title: string;
  url: string;
  platform: string;
  channel: string;
  section: 'official' | 'official_hi' | 'third_party' | 'secondary' | 'platform';
  kind: string;
  ps: string;
  evidence: 'A' | 'B' | 'C' | 'D';
  published: string | null;
  duration_seconds: number | null;
  language: string;
  language_raw: string;
  topics: string[];
  captions: string;
  has_transcript: boolean;
  video_id: string | null;
  thumb: string | null;
  views: number | null;
  categories: string[];
  is_short: boolean | null;
  notes?: string;
  library_missing?: boolean;
}

export const CATALOGUE: CatalogueItem[] = (catalogueData as any).items;
export const CATALOGUE_SUMMARY = (catalogueData as any).summary as {
  total: number;
  youtube: number;
  by_section: Record<string, number>;
  by_evidence: Record<string, number>;
  with_transcript: number;
  library_rows: number;
  library_missing: number;
};

const CATALOGUE_BY_ID = new Map(CATALOGUE.map((i) => [i.id, i]));

export const SECTION_LABEL: Record<string, string> = {
  official: 'Official channel',
  official_hi: 'Trilok Akhada (Hindi)',
  third_party: 'Third-party',
  secondary: 'Clip / Short',
  platform: 'Platform',
};

export const EVIDENCE_LEGEND: Record<string, string> = {
  A: 'official channel or platform',
  B: 'third-party item that clearly names and features him',
  C: 'clip, re-edit or alias-only attribution',
  D: 'unverified — treat with care',
};

export function getCatalogue(): CatalogueItem[] {
  return CATALOGUE;
}

export function getCatalogueItem(id: string): CatalogueItem | undefined {
  return CATALOGUE_BY_ID.get(id);
}

/** Catalogue rows that are not in the transcribed dataset, shaped like `Video`. */
export function asVideo(item: CatalogueItem): Video {
  return {
    id: item.id,
    title: item.title,
    title_raw: item.title,
    url: item.url,
    thumbnail: item.thumb || '',
    duration_seconds: item.duration_seconds,
    duration_string: item.duration_seconds ? fmtClock(item.duration_seconds) : null,
    upload_date: item.published,
    view_count: item.views,
    like_count: null,
    description: item.notes || '',
    tags: item.topics,
    language: item.language === 'hi' ? 'Hindi' : item.language === 'en' ? 'English' : item.language,
    categories: [],
    playlists: [],
    availability: 'public',
    is_short: !!item.is_short,
    has_transcript: false,
  };
}

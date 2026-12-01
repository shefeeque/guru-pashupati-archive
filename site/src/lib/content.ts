import fs from 'node:fs';
import path from 'node:path';

// The site is built from site/, so the dataset lives one level up.
const dataDir = path.resolve(process.cwd(), '..', 'data');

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
}

let _videos: Video[] | null = null;

export function getVideos(): Video[] {
  if (!_videos) {
    const raw = JSON.parse(fs.readFileSync(path.join(dataDir, 'videos_enriched.json'), 'utf8'));
    _videos = (raw.videos as Video[]).filter((v) => (v.availability || 'public') === 'public');
  }
  return _videos;
}

export function getVideo(id: string): Video | undefined {
  return getVideos().find((v) => v.id === id);
}

export function getTranscript(id: string): Transcript | null {
  const f = path.join(dataDir, 'transcripts', `${id}.json`);
  if (!fs.existsSync(f)) return null;
  return JSON.parse(fs.readFileSync(f, 'utf8'));
}

/** Videos sharing the primary category, most viewed first. */
export function related(video: Video, limit = 6): Video[] {
  const primary = video.categories[0] || 'General / Other';
  const pool = getVideos().filter((v) => v.id !== video.id && v.categories.includes(primary));
  pool.sort((a, b) => (b.view_count || 0) - (a.view_count || 0));
  const samePlaylist = video.playlists.length
    ? getVideos().filter(
        (v) =>
          v.id !== video.id &&
          !pool.slice(0, limit).some((p) => p.id === v.id) &&
          v.playlists.some((p) => video.playlists.includes(p)),
      )
    : [];
  return [...pool.slice(0, limit), ...samePlaylist].slice(0, limit);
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

export function slugify(name: string): string {
  return name
    .toLowerCase()
    .replace(/&/g, 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');
}

export function categories(): string[] {
  const set = new Set<string>();
  for (const v of getVideos()) v.categories.forEach((c) => set.add(c));
  return [...set].sort();
}

export function videosInCategory(category: string): Video[] {
  return getVideos()
    .filter((v) => v.categories.includes(category))
    .sort((a, b) => (b.upload_date || '').localeCompare(a.upload_date || ''));
}

export function playlists(): { title: string; videos: Video[] }[] {
  const map = new Map<string, Video[]>();
  for (const v of getVideos()) {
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

export const CATEGORY_BLURB: Record<string, string> = {
  'Karma & Mahapaap': 'Karma, ancestral debt, paap and punya — how actions bind, and the practices given to clear them.',
  'Health, Longevity & Immortality': 'Healing protocols, disease-specific guidance, Ayurvedic constitution, longevity and immortality practices.',
  'Mind Mastery & Daily Life': 'Senses, focus, emotion, fear and habit — practical mind work for ordinary life.',
  'Practical Techniques': 'Mantras, mudras, pranayama, sadhana and yagna: the do-this-then-that instructions.',
  'Challenges & Structured Practices': 'Timed, structured commitments — the HARD challenge and similar sequenced practices.',
  'Relationships, Masculinity & Society': 'Relationships, ego, trust, gender dynamics, family and the social field.',
  'Bhairav Baba & Lineage': 'Bhairav, Mahavatar Babaji, the Nath lineage, gurukul, Trilok Akhada and the parampara.',
  'Dharma Upadesh & Philosophy': 'Dharma, yuga, truth, purpose, death and rebirth — the doctrinal talks.',
  'Q&A, Live Sessions': 'Audience questions and live satsang recordings.',
  'Scriptures & Teachings': 'Bhagavad Gita, Puranas, Upanishads and other textual expositions.',
  'General / Other': 'Talks that did not match a theme strongly enough to be filed elsewhere.',
};

import type { APIRoute } from 'astro';
import { getCatalogue, getVideo, SECTION_LABEL } from '../../lib/content';

/**
 * Authenticated catalogue for the interactive grid.
 *
 * Serves the merged catalogue (TRI-2 source library + local harvest), so the grid covers
 * every catalogued recording, not only the transcribed ones. Middleware gates this route:
 * nothing here is reachable without a session.
 */
export const GET: APIRoute = async () => {
  const rows = getCatalogue().map((item) => {
    const local = getVideo(item.id);
    return {
      id: item.id,
      sl_id: item.sl_id,
      title: item.title,
      thumbnail: item.thumb || '',
      upload_date: item.published,
      duration_seconds: item.duration_seconds,
      duration_string: item.duration_seconds ? fmt(item.duration_seconds) : null,
      view_count: item.views,
      language: item.language === 'hi' ? 'Hindi' : item.language === 'en' ? 'English' : 'Other',
      has_transcript: item.has_transcript,
      categories: local?.categories || [],
      playlists: local?.playlists || [],
      description: local?.description || '',
      topics: item.topics,
      channel: item.channel,
      section: item.section,
      section_label: SECTION_LABEL[item.section] || item.section,
      evidence: item.evidence,
      kind: item.kind,
      is_short: item.is_short,
      platform: item.platform,
    };
  });

  return new Response(JSON.stringify({ videos: rows, total: rows.length }), {
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'private, max-age=60',
    },
  });
};

function fmt(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`;
}

import type { APIRoute } from 'astro';
import { getDB } from '../../lib/db';
import { audit } from '../../lib/auth';

export const POST: APIRoute = async (ctx) => {
  const user = ctx.locals.user!;
  const db = getDB(ctx);
  const form = await ctx.request.formData();
  const videoId = String(form.get('video_id') || '');
  const back = String(form.get('back') || (videoId ? `/v/${videoId}/#research` : '/'));
  const safeBack = back.startsWith('/') ? back : '/';
  if (!videoId) return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);

  const has = await db
    .prepare('SELECT 1 AS ok FROM bookmarks WHERE user_id = ? AND video_id = ?')
    .bind(user.id, videoId)
    .first();

  if (has) {
    await db.prepare('DELETE FROM bookmarks WHERE user_id = ? AND video_id = ?').bind(user.id, videoId).run();
    await audit(db, user.id, 'bookmark.removed', videoId);
  } else {
    await db
      .prepare('INSERT INTO bookmarks (user_id, video_id, created_at) VALUES (?, ?, ?)')
      .bind(user.id, videoId, new Date().toISOString())
      .run();
    await audit(db, user.id, 'bookmark.added', videoId);
  }
  return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);
};

import type { APIRoute } from 'astro';
import { getDB } from '../../lib/db';
import { audit, newId } from '../../lib/auth';

/**
 * Note writes for the signed-in user only. Private notes are never readable by
 * anyone else; shared notes are exposed on the talk page to owner/editor.
 */
export const POST: APIRoute = async (ctx) => {
  const user = ctx.locals.user!;
  const db = getDB(ctx);
  const form = await ctx.request.formData();
  const intent = String(form.get('intent') || '');
  const videoId = String(form.get('video_id') || '');
  const back = String(form.get('back') || (videoId ? `/v/${videoId}/#research` : '/notes'));
  const safeBack = back.startsWith('/') ? back : '/notes';

  if (intent === 'delete_own') {
    const id = String(form.get('id') || '');
    await db.prepare('DELETE FROM notes WHERE id = ? AND user_id = ?').bind(id, user.id).run();
    await audit(db, user.id, 'note.deleted', id);
    return Response.redirect(new URL('/notes', ctx.url).toString(), 303);
  }

  if (!videoId) return Response.redirect(new URL('/notes', ctx.url).toString(), 303);

  if (intent === 'delete_note') {
    await db.prepare('DELETE FROM notes WHERE user_id = ? AND video_id = ?').bind(user.id, videoId).run();
    await audit(db, user.id, 'note.deleted', videoId);
    return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);
  }

  if (intent === 'save_note') {
    const body = String(form.get('body') || '').trim().slice(0, 20000);
    const visibility = String(form.get('visibility') || 'private') === 'shared' ? 'shared' : 'private';
    if (!body) {
      await db.prepare('DELETE FROM notes WHERE user_id = ? AND video_id = ?').bind(user.id, videoId).run();
      return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);
    }
    const now = new Date().toISOString();
    const existing = await db
      .prepare('SELECT id FROM notes WHERE user_id = ? AND video_id = ?')
      .bind(user.id, videoId)
      .first();
    if (existing) {
      await db
        .prepare('UPDATE notes SET body = ?, visibility = ?, updated_at = ? WHERE id = ?')
        .bind(body, visibility, now, existing.id)
        .run();
      await audit(db, user.id, 'note.updated', videoId, { visibility });
    } else {
      await db
        .prepare(
          `INSERT INTO notes (id, user_id, video_id, body, visibility, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)`,
        )
        .bind(newId('not'), user.id, videoId, body, visibility, now, now)
        .run();
      await audit(db, user.id, 'note.created', videoId, { visibility });
    }
    return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);
  }

  return Response.redirect(new URL(safeBack, ctx.url).toString(), 303);
};

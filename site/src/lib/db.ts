/**
 * Access to the D1 binding and a few typed helpers.
 *
 * The Cloudflare adapter exposes bindings on `locals.runtime.env`; in dev that is
 * backed by the local miniflare database declared in wrangler.toml.
 */

import type { APIContext } from 'astro';

export function getDB(context: { locals: App.Locals } | APIContext): any {
  const db = (context.locals as any)?.runtime?.env?.DB;
  if (!db) {
    throw new Error(
      'D1 binding "DB" is not available. Locally: check site/wrangler.toml. In production: add the D1 binding to the Pages project.',
    );
  }
  return db;
}

export async function countUsers(db: any): Promise<number> {
  const row = await db.prepare('SELECT COUNT(*) AS n FROM users').first();
  return row?.n ?? 0;
}

export async function getUserByEmail(db: any, email: string): Promise<any | null> {
  return db.prepare('SELECT * FROM users WHERE email = ? COLLATE NOCASE').bind(email.trim()).first();
}

export async function getUserById(db: any, id: string): Promise<any | null> {
  return db.prepare('SELECT * FROM users WHERE id = ?').bind(id).first();
}

export async function listUsers(db: any): Promise<any[]> {
  const res = await db
    .prepare(
      `SELECT id, email, name, role, is_active, created_at, last_login_at,
              (SELECT COUNT(*) FROM notes n WHERE n.user_id = users.id) AS notes,
              (SELECT COUNT(*) FROM bookmarks b WHERE b.user_id = users.id) AS bookmarks
         FROM users ORDER BY created_at`,
    )
    .all();
  return res.results ?? [];
}

export async function notesForVideo(db: any, videoId: string, viewer: { id: string; role: string }) {
  // everyone sees their own notes; shared notes are visible to owner/editor
  const res = await db
    .prepare(
      `SELECT n.id, n.user_id, n.body, n.visibility, n.updated_at, u.email, u.name
         FROM notes n JOIN users u ON u.id = n.user_id
        WHERE n.video_id = ?
          AND (n.user_id = ? OR (n.visibility = 'shared' AND ? IN ('owner','editor')))
        ORDER BY n.updated_at DESC`,
    )
    .bind(videoId, viewer.id, viewer.role)
    .all();
  return res.results ?? [];
}

export async function bookmarkState(db: any, userId: string, videoId: string): Promise<boolean> {
  const row = await db
    .prepare('SELECT 1 AS ok FROM bookmarks WHERE user_id = ? AND video_id = ?')
    .bind(userId, videoId)
    .first();
  return Boolean(row);
}

export async function countStats(db: any) {
  const [users, notes, bookmarks, sessions] = await Promise.all([
    db.prepare('SELECT COUNT(*) AS n FROM users').first(),
    db.prepare('SELECT COUNT(*) AS n FROM notes').first(),
    db.prepare('SELECT COUNT(*) AS n FROM bookmarks').first(),
    db.prepare('SELECT COUNT(*) AS n FROM sessions WHERE expires_at > ?').bind(new Date().toISOString()).first(),
  ]);
  return {
    users: users?.n ?? 0,
    notes: notes?.n ?? 0,
    bookmarks: bookmarks?.n ?? 0,
    sessions: sessions?.n ?? 0,
  };
}

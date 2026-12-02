import type { APIRoute } from 'astro';
import { getDB, getUserByEmail } from '../../../lib/db';
import { SESSION_COOKIE, audit, createSession, hashPassword, newId, passwordProblem, sha256Hex } from '../../../lib/auth';
import { isRole } from '../../../lib/rbac';

async function loadInvite(db: any, raw: string) {
  if (!raw) return null;
  const hash = await sha256Hex(raw);
  return db
    .prepare('SELECT * FROM invites WHERE token_hash = ? AND used_at IS NULL AND expires_at > ?')
    .bind(hash, new Date().toISOString())
    .first();
}

export const POST: APIRoute = async (ctx) => {
  const db = getDB(ctx);
  const raw = ctx.params.token || '';
  const invite = await loadInvite(db, raw);
  if (!invite) return ctx.redirect('/login', 303);

  const form = await ctx.request.formData();
  const name = String(form.get('name') || '').trim().slice(0, 80);
  const password = String(form.get('password') || '');
  const confirm = String(form.get('confirm') || '');

  if (!name) return ctx.redirect(`/invite/${raw}?error=name`, 303);
  if (passwordProblem(password)) return ctx.redirect(`/invite/${raw}?error=weak`, 303);
  if (password !== confirm) return ctx.redirect(`/invite/${raw}?error=mismatch`, 303);
  if (!isRole(invite.role)) return ctx.redirect('/login', 303);

  const hash = await hashPassword(password);
  const now = new Date().toISOString();
  const existing = await getUserByEmail(db, invite.email);
  let userId: string;

  if (existing) {
    // Password reset / role refresh for an account that already exists.
    userId = existing.id;
    await db
      .prepare(
        "UPDATE users SET password_hash = ?, role = ?, is_active = 1, name = COALESCE(NULLIF(?, ''), name) WHERE id = ?",
      )
      .bind(hash, invite.role, name, userId)
      .run();
    await db.prepare('DELETE FROM sessions WHERE user_id = ?').bind(userId).run();
    await audit(db, userId, 'user.password_reset', invite.email);
  } else {
    userId = newId('usr');
    await db
      .prepare(
        `INSERT INTO users (id, email, name, role, password_hash, is_active, created_at, created_by)
         VALUES (?, ?, ?, ?, ?, 1, ?, ?)`,
      )
      .bind(userId, invite.email, name, invite.role, hash, now, invite.created_by)
      .run();
    await audit(db, invite.created_by, 'user.created', invite.email, { role: invite.role });
  }

  await db.prepare('UPDATE invites SET used_at = ?, used_by = ? WHERE id = ?').bind(now, userId, invite.id).run();

  const { token, maxAge } = await createSession(db, userId, ctx.request);
  ctx.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: ctx.url.protocol === 'https:',
    sameSite: 'lax',
    path: '/',
    maxAge,
  });
  await audit(db, userId, 'login.success', invite.email, { via: 'invite' });
  return ctx.redirect('/', 303);
};

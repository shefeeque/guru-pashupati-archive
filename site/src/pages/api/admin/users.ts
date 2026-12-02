import type { APIRoute } from 'astro';
import { getDB, getUserByEmail } from '../../../lib/db';
import { audit, newId, randomToken, sha256Hex } from '../../../lib/auth';
import { can, isRole } from '../../../lib/rbac';

export const POST: APIRoute = async (ctx) => {
  const viewer = ctx.locals.user!;
  if (!can(viewer.role, 'manage:users')) return new Response('Forbidden', { status: 403 });

  const db = getDB(ctx);
  const form = await ctx.request.formData();
  const intent = String(form.get('intent') || '');

  if (intent === 'invite') {
    const email = String(form.get('email') || '').trim().toLowerCase();
    const role = String(form.get('role') || 'viewer');
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || !isRole(role)) {
      return ctx.redirect('/admin/users?error=input', 303);
    }
    if (role === 'owner' && viewer.role !== 'owner') {
      return ctx.redirect('/admin/users?error=forbidden', 303);
    }
    const token = randomToken(24);
    const expires = new Date(Date.now() + 72 * 3600_000).toISOString();
    await db
      .prepare(
        `INSERT INTO invites (id, email, role, token_hash, created_by, created_at, expires_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`,
      )
      .bind(newId('inv'), email, role, await sha256Hex(token), viewer.id, new Date().toISOString(), expires)
      .run();
    await audit(db, viewer.id, 'invite.created', email, { role });
    return ctx.redirect(`/admin/users?new=${token}&for=${encodeURIComponent(email)}`, 303);
  }

  if (intent === 'set_role') {
    const id = String(form.get('user_id') || '');
    const role = String(form.get('role') || '');
    if (!isRole(role)) return ctx.redirect('/admin/users?error=input', 303);
    if (id === viewer.id) return ctx.redirect('/admin/users?error=self', 303);
    if (role === 'owner' && viewer.role !== 'owner') return ctx.redirect('/admin/users?error=forbidden', 303);
    await db.prepare('UPDATE users SET role = ? WHERE id = ?').bind(role, id).run();
    await audit(db, viewer.id, 'user.role_changed', id, { role });
    return ctx.redirect('/admin/users?ok=role', 303);
  }

  if (intent === 'toggle_active') {
    const id = String(form.get('user_id') || '');
    if (id === viewer.id) return ctx.redirect('/admin/users?error=self', 303);
    const row = await db.prepare('SELECT is_active FROM users WHERE id = ?').bind(id).first();
    if (row) {
      const next = row.is_active ? 0 : 1;
      await db.prepare('UPDATE users SET is_active = ? WHERE id = ?').bind(next, id).run();
      if (!next) await db.prepare('DELETE FROM sessions WHERE user_id = ?').bind(id).run();
      await audit(db, viewer.id, next ? 'user.enabled' : 'user.disabled', id);
    }
    return ctx.redirect('/admin/users?ok=active', 303);
  }

  if (intent === 'revoke_invite') {
    const id = String(form.get('invite_id') || '');
    await db.prepare('DELETE FROM invites WHERE id = ?').bind(id).run();
    await audit(db, viewer.id, 'invite.revoked', id);
    return ctx.redirect('/admin/users?ok=revoked', 303);
  }

  return ctx.redirect('/admin/users', 303);
};

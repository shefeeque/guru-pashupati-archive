import type { APIRoute } from 'astro';
import { getDB } from '../../lib/db';
import { audit, hashPassword, passwordProblem, verifyPassword } from '../../lib/auth';

export const POST: APIRoute = async (ctx) => {
  const user = ctx.locals.user!;
  const db = getDB(ctx);
  const form = await ctx.request.formData();
  const intent = String(form.get('intent') || '');

  if (intent === 'change_password') {
    const current = String(form.get('current') || '');
    const next = String(form.get('next') || '');
    const confirm = String(form.get('confirm') || '');
    if (next !== confirm) return ctx.redirect('/account?error=mismatch', 303);
    if (passwordProblem(next)) return ctx.redirect('/account?error=weak', 303);

    const row = await db.prepare('SELECT password_hash FROM users WHERE id = ?').bind(user.id).first();
    if (!row || !(await verifyPassword(current, row.password_hash))) {
      await audit(db, user.id, 'password.change_failed', user.email);
      return ctx.redirect('/account?error=current', 303);
    }

    await db
      .prepare('UPDATE users SET password_hash = ? WHERE id = ?')
      .bind(await hashPassword(next), user.id)
      .run();
    await db.prepare('DELETE FROM sessions WHERE user_id = ? AND id != ?').bind(user.id, user.sessionId).run();
    await audit(db, user.id, 'password.changed', user.email);
    return ctx.redirect('/account?ok=password', 303);
  }

  if (intent === 'sign_out_others') {
    await db.prepare('DELETE FROM sessions WHERE user_id = ? AND id != ?').bind(user.id, user.sessionId).run();
    await audit(db, user.id, 'session.revoke_others', user.email);
    return ctx.redirect('/account?ok=sessions', 303);
  }

  return ctx.redirect('/account', 303);
};

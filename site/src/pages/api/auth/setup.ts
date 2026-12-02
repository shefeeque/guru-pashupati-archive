import type { APIRoute } from 'astro';
import { countUsers, getDB, getUserByEmail } from '../../../lib/db';
import { SESSION_COOKIE, audit, createSession, hashPassword, newId, passwordProblem } from '../../../lib/auth';

export const POST: APIRoute = async (ctx) => {
  const origin = ctx.request.headers.get('origin');
  if (origin) {
    try {
      if (new URL(origin).host !== ctx.url.host) return new Response('Bad origin', { status: 400 });
    } catch {
      return new Response('Bad origin', { status: 400 });
    }
  }

  const db = getDB(ctx);
  if ((await countUsers(db)) > 0) return ctx.redirect('/login?error=locked', 303);

  const form = await ctx.request.formData();
  const name = String(form.get('name') || '').trim().slice(0, 80);
  const email = String(form.get('email') || '').trim().toLowerCase();
  const password = String(form.get('password') || '');
  const confirm = String(form.get('confirm') || '');

  if (!name) return ctx.redirect('/setup?error=name', 303);
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return ctx.redirect('/setup?error=email', 303);
  if (await getUserByEmail(db, email)) return ctx.redirect('/setup?error=exists', 303);
  if (passwordProblem(password)) return ctx.redirect('/setup?error=weak', 303);
  if (password !== confirm) return ctx.redirect('/setup?error=mismatch', 303);

  const hash = await hashPassword(password);
  const id = newId('usr');
  await db
    .prepare(
      `INSERT INTO users (id, email, name, role, password_hash, is_active, created_at)
       VALUES (?, ?, ?, 'owner', ?, 1, ?)`,
    )
    .bind(id, email, name, hash, new Date().toISOString())
    .run();

  await audit(db, id, 'user.bootstrap_owner', email);

  const { token, maxAge } = await createSession(db, id, ctx.request);
  ctx.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: ctx.url.protocol === 'https:',
    sameSite: 'lax',
    path: '/',
    maxAge,
  });
  return ctx.redirect('/', 303);
};

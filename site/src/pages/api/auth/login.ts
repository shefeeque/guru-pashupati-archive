import type { APIRoute } from 'astro';
import { getDB, getUserByEmail } from '../../../lib/db';
import {
  SESSION_COOKIE,
  audit,
  clearFailures,
  createSession,
  pruneSessions,
  rateLimited,
  recordFailure,
  verifyPassword,
} from '../../../lib/auth';

function sameOrigin(ctx: { request: Request; url: URL }): boolean {
  const origin = ctx.request.headers.get('origin');
  if (!origin) return true; // non-browser clients
  try {
    return new URL(origin).host === ctx.url.host;
  } catch {
    return false;
  }
}

export const POST: APIRoute = async (ctx) => {
  if (!sameOrigin(ctx)) return new Response('Bad origin', { status: 400 });

  const form = await ctx.request.formData();
  const email = String(form.get('email') || '').trim().toLowerCase();
  const password = String(form.get('password') || '');
  const rawNext = String(form.get('next') || '/');
  const next = rawNext.startsWith('/') && !rawNext.startsWith('//') ? rawNext : '/';

  if (!email || !password) return ctx.redirect('/login?error=missing', 303);

  const db = getDB(ctx);
  const ip = ctx.request.headers.get('cf-connecting-ip') || 'local';
  const key = `login:${ip}:${email}`;

  if (await rateLimited(db, key, 8, 10)) {
    await audit(db, null, 'login.rate_limited', email, { ip });
    return ctx.redirect(`/login?error=rate&next=${encodeURIComponent(next)}`, 303);
  }

  const user = await getUserByEmail(db, email);
  const ok = user ? await verifyPassword(password, user.password_hash) : false;

  if (!user || !ok) {
    await recordFailure(db, key, 10);
    await audit(db, null, 'login.failed', email, { ip });
    return ctx.redirect(`/login?error=bad&next=${encodeURIComponent(next)}`, 303);
  }
  if (!user.is_active) {
    await audit(db, null, 'login.disabled', email, { ip });
    return ctx.redirect('/login?error=disabled', 303);
  }

  await clearFailures(db, key);
  await pruneSessions(db, user.id);
  const { token, maxAge } = await createSession(db, user.id, ctx.request);

  ctx.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: ctx.url.protocol === 'https:',
    sameSite: 'lax',
    path: '/',
    maxAge,
  });

  await db
    .prepare('UPDATE users SET last_login_at = ? WHERE id = ?')
    .bind(new Date().toISOString(), user.id)
    .run();
  await audit(db, user.id, 'login.success', email, { ip });
  return ctx.redirect(next, 303);
};

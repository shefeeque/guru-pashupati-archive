import type { APIRoute } from 'astro';
import { SESSION_COOKIE, audit, deleteSession } from '../lib/auth';
import { getDB } from '../lib/db';

export const POST: APIRoute = async (ctx) => {
  const token = ctx.cookies.get(SESSION_COOKIE)?.value;
  const user = ctx.locals.user;
  try {
    await deleteSession(getDB(ctx), token);
    if (user) await audit(getDB(ctx), user.id, 'logout', user.email);
  } catch {
    /* binding missing — still clear the cookie */
  }
  ctx.cookies.delete(SESSION_COOKIE, { path: '/' });
  return ctx.redirect('/login', 303);
};

export const GET: APIRoute = async (ctx) => ctx.redirect('/', 302);

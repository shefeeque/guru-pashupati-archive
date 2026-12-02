import { defineMiddleware } from 'astro:middleware';
import { readSession, SESSION_COOKIE } from './lib/auth';
import { countUsers, getDB } from './lib/db';

/**
 * Gate every page. Anything not on the allowlist needs a valid session; API calls
 * get a JSON 401 instead of a redirect so the client can react.
 */

const OPEN_EXACT = new Set([
  '/login',
  '/setup',
  '/api/auth/login',
  '/api/auth/setup',
  '/robots.txt',
  '/favicon.svg',
  '/favicon.ico',
  '/manifest.webmanifest',
]);

const OPEN_PREFIX = ['/_astro/', '/_image', '/invite/', '/api/invite/'];

function isOpen(pathname: string): boolean {
  if (OPEN_EXACT.has(pathname)) return true;
  return OPEN_PREFIX.some((p) => pathname.startsWith(p));
}

export const onRequest = defineMiddleware(async (context, next) => {
  const { url, locals, cookies, redirect } = context;
  const pathname = url.pathname;

  // Security headers on every response.
  const harden = (response: Response) => {
    // Redirects (Response.redirect) and some adapter responses have immutable
    // headers, so copy them into a fresh Headers object before adding ours.
    const headers = new Headers(response.headers);
    const out = new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
    out.headers.set('X-Content-Type-Options', 'nosniff');
    out.headers.set('X-Frame-Options', 'DENY');
    out.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
    out.headers.set('Permissions-Policy', 'geolocation=(), microphone=(), camera=()');
    out.headers.set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
    out.headers.set(
      'Content-Security-Policy',
      [
        "default-src 'self'",
        "img-src 'self' https://i.ytimg.com data:",
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com data:",
        "script-src 'self' 'unsafe-inline'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'",
      ].join('; '),
    );
    return out;
  };

  let db: any = null;
  try {
    db = getDB(context);
  } catch {
    db = null;
  }

  // First run: no accounts yet -> send everything to /setup.
  if (db) {
    try {
      const n = await countUsers(db);
      if (n === 0 && pathname !== '/setup' && !pathname.startsWith('/api/auth/setup')) {
        return harden(
          pathname.startsWith('/api/')
            ? new Response(JSON.stringify({ error: 'setup_required' }), {
                status: 428,
                headers: { 'content-type': 'application/json' },
              })
            : redirect('/setup', 302),
        );
      }
      if (n > 0 && pathname === '/setup') return harden(redirect('/', 302));
    } catch {
      /* table missing on very first boot: fall through to auth */
    }
  }

  const token = cookies.get(SESSION_COOKIE)?.value;
  const user = db ? await readSession(db, token).catch(() => null) : null;
  locals.user = user;

  if (isOpen(pathname)) {
    const response = await next();
    return harden(response);
  }

  if (!user) {
    if (pathname.startsWith('/api/')) {
      return harden(
        new Response(JSON.stringify({ error: 'unauthorized' }), {
          status: 401,
          headers: { 'content-type': 'application/json' },
        }),
      );
    }
    const next = pathname + url.search;
    return harden(redirect(`/login?next=${encodeURIComponent(next)}`, 302));
  }

  // CSRF: state-changing requests must come from our own origin.
  if (!['GET', 'HEAD', 'OPTIONS'].includes(context.request.method)) {
    const origin = context.request.headers.get('origin');
    if (origin) {
      try {
        if (new URL(origin).host !== url.host) {
          return harden(new Response('Cross-origin request refused', { status: 403 }));
        }
      } catch {
        return harden(new Response('Bad origin', { status: 400 }));
      }
    }
  }

  const response = await next();
  return harden(response);
});

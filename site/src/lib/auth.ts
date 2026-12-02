/**
 * Password hashing, sessions, rate limiting and audit logging.
 *
 * Passwords: PBKDF2-HMAC-SHA256 via WebCrypto (Workers have no bcrypt/scrypt).
 * Iterations are tuned for the Workers CPU budget — see README before raising them
 * on the free plan.
 */

import type { Role } from './rbac';

export const SESSION_COOKIE = 'gp_session';
const SESSION_DAYS = 30;
const ITERATIONS = 100_000;

export interface SessionUser {
  id: string;
  email: string;
  name: string | null;
  role: Role;
  sessionId: string;
}

// ---------- encoding helpers ----------

function bytesToB64(bytes: Uint8Array): string {
  let s = '';
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s);
}

function b64ToBytes(s: string): Uint8Array {
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export function randomToken(bytes = 32): string {
  const buf = crypto.getRandomValues(new Uint8Array(bytes));
  return bytesToB64(buf).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function newId(prefix: string): string {
  return `${prefix}_${randomToken(12)}`;
}

export async function sha256Hex(input: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(input));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// ---------- passwords ----------

async function derive(password: string, salt: Uint8Array, iterations: number): Promise<Uint8Array> {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, [
    'deriveBits',
  ]);
  const bits = await crypto.subtle.deriveBits(
    { name: 'PBKDF2', salt, iterations, hash: 'SHA-256' },
    key,
    256,
  );
  return new Uint8Array(bits);
}

/** Format: pbkdf2$<iterations>$<salt b64>$<hash b64> */
export async function hashPassword(password: string): Promise<string> {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const hash = await derive(password, salt, ITERATIONS);
  return `pbkdf2$${ITERATIONS}$${bytesToB64(salt)}$${bytesToB64(hash)}`;
}

export async function verifyPassword(password: string, stored: string): Promise<boolean> {
  const [scheme, iterStr, saltB64, hashB64] = (stored || '').split('$');
  if (scheme !== 'pbkdf2' || !iterStr || !saltB64 || !hashB64) return false;
  const expected = b64ToBytes(hashB64);
  const actual = await derive(password, b64ToBytes(saltB64), Number(iterStr));
  if (actual.length !== expected.length) return false;
  // constant-time compare
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= expected[i] ^ actual[i];
  return diff === 0;
}

/** Lightweight policy; the UI shows the same text. */
export function passwordProblem(password: string): string | null {
  if (typeof password !== 'string') return 'Password is required';
  if (password.length < 12) return 'Use at least 12 characters';
  if (password.length > 200) return 'Password is too long';
  if (!/[a-zA-Z]/.test(password) || !/[0-9!-/:-@[-`{-~]/.test(password))
    return 'Mix letters with numbers or symbols';
  return null;
}

// ---------- sessions ----------

export async function createSession(
  db: any,
  userId: string,
  req: Request,
): Promise<{ token: string; expiresAt: string; maxAge: number }> {
  const token = randomToken(32);
  const tokenHash = await sha256Hex(token);
  const now = new Date();
  const expires = new Date(now.getTime() + SESSION_DAYS * 86400_000);
  await db
    .prepare(
      `INSERT INTO sessions (id, user_id, token_hash, created_at, expires_at, ip, user_agent)
       VALUES (?, ?, ?, ?, ?, ?, ?)`,
    )
    .bind(
      newId('ses'),
      userId,
      tokenHash,
      now.toISOString(),
      expires.toISOString(),
      req.headers.get('cf-connecting-ip') || null,
      (req.headers.get('user-agent') || '').slice(0, 300),
    )
    .run();
  return { token, expiresAt: expires.toISOString(), maxAge: SESSION_DAYS * 86400 };
}

export async function readSession(db: any, token: string | undefined | null): Promise<SessionUser | null> {
  if (!token) return null;
  const tokenHash = await sha256Hex(token);
  const row = await db
    .prepare(
      `SELECT s.id AS session_id, s.expires_at, u.id, u.email, u.name, u.role, u.is_active
         FROM sessions s JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ?`,
    )
    .bind(tokenHash)
    .first();
  if (!row || !row.is_active) return null;
  if (new Date(row.expires_at).getTime() < Date.now()) {
    await db.prepare('DELETE FROM sessions WHERE id = ?').bind(row.session_id).run();
    return null;
  }
  return {
    id: row.id,
    email: row.email,
    name: row.name ?? null,
    role: row.role as Role,
    sessionId: row.session_id,
  };
}

export async function deleteSession(db: any, token: string | undefined | null): Promise<void> {
  if (!token) return;
  const tokenHash = await sha256Hex(token);
  await db.prepare('DELETE FROM sessions WHERE token_hash = ?').bind(tokenHash).run();
}

/** Housekeeping: drop expired sessions for a user (called on login). */
export async function pruneSessions(db: any, userId: string): Promise<void> {
  await db
    .prepare('DELETE FROM sessions WHERE user_id = ? AND expires_at < ?')
    .bind(userId, new Date().toISOString())
    .run();
}

// ---------- rate limiting ----------

export async function rateLimited(db: any, key: string, limit = 8, windowMinutes = 10): Promise<boolean> {
  const row = await db.prepare('SELECT key, count, first_at FROM login_attempts WHERE key = ?').bind(key).first();
  if (!row) return false;
  const ageMin = (Date.now() - new Date(row.first_at).getTime()) / 60000;
  if (ageMin > windowMinutes) {
    await db.prepare('DELETE FROM login_attempts WHERE key = ?').bind(key).run();
    return false;
  }
  return row.count >= limit;
}

export async function recordFailure(db: any, key: string, windowMinutes = 10): Promise<void> {
  const row = await db.prepare('SELECT count, first_at FROM login_attempts WHERE key = ?').bind(key).first();
  if (!row) {
    await db
      .prepare('INSERT INTO login_attempts (key, count, first_at) VALUES (?, 1, ?)')
      .bind(key, new Date().toISOString())
      .run();
    return;
  }
  const ageMin = (Date.now() - new Date(row.first_at).getTime()) / 60000;
  if (ageMin > windowMinutes) {
    await db
      .prepare('UPDATE login_attempts SET count = 1, first_at = ? WHERE key = ?')
      .bind(new Date().toISOString(), key)
      .run();
  } else {
    await db.prepare('UPDATE login_attempts SET count = count + 1 WHERE key = ?').bind(key).run();
  }
}

export async function clearFailures(db: any, key: string): Promise<void> {
  await db.prepare('DELETE FROM login_attempts WHERE key = ?').bind(key).run();
}

// ---------- audit ----------

export async function audit(
  db: any,
  actorId: string | null,
  action: string,
  target?: string | null,
  meta?: unknown,
): Promise<void> {
  await db
    .prepare('INSERT INTO audit_log (id, actor_id, action, target, meta, created_at) VALUES (?, ?, ?, ?, ?, ?)')
    .bind(
      newId('aud'),
      actorId,
      action,
      target ?? null,
      meta ? JSON.stringify(meta).slice(0, 1000) : null,
      new Date().toISOString(),
    )
    .run();
}

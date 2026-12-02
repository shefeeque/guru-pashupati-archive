/**
 * Roles and permissions.
 *
 * Four levels, coarse enough to reason about, fine enough to share the hub:
 *
 *   viewer       read the archive, keep private notes and bookmarks
 *   contributor  + create/edit shared collections, add tags to videos
 *   editor       + edit the taxonomy and other people's shared curation, read the audit log
 *   owner        + manage users and invites, change settings
 *
 * Always check permissions on the server. UI hiding is cosmetic only.
 */

export type Role = 'owner' | 'editor' | 'contributor' | 'viewer';

export type Permission =
  | 'read:content'
  | 'write:own_notes'
  | 'write:shared_collections'
  | 'curate:video_tags'
  | 'curate:taxonomy'
  | 'view:audit'
  | 'manage:users'
  | 'admin:settings';

const MATRIX: Record<Role, Permission[]> = {
  viewer: ['read:content', 'write:own_notes'],
  contributor: ['read:content', 'write:own_notes', 'write:shared_collections', 'curate:video_tags'],
  editor: [
    'read:content',
    'write:own_notes',
    'write:shared_collections',
    'curate:video_tags',
    'curate:taxonomy',
    'view:audit',
  ],
  owner: [
    'read:content',
    'write:own_notes',
    'write:shared_collections',
    'curate:video_tags',
    'curate:taxonomy',
    'view:audit',
    'manage:users',
    'admin:settings',
  ],
};

export const ROLES: Role[] = ['owner', 'editor', 'contributor', 'viewer'];

export const ROLE_LABEL: Record<Role, string> = {
  owner: 'Owner',
  editor: 'Editor',
  contributor: 'Contributor',
  viewer: 'Viewer',
};

export const ROLE_BLURB: Record<Role, string> = {
  owner: 'Everything, including users, invites and settings',
  editor: 'Taxonomy, all shared curation, audit log',
  contributor: 'Shared collections and video tags',
  viewer: 'Read the archive, private notes and bookmarks',
};

export function isRole(value: unknown): value is Role {
  return typeof value === 'string' && (ROLES as string[]).includes(value);
}

export function can(role: Role | undefined | null, permission: Permission): boolean {
  if (!role) return false;
  return MATRIX[role]?.includes(permission) ?? false;
}

export function permissionsOf(role: Role): Permission[] {
  return MATRIX[role] ?? [];
}

/** Rank for "at least this role" checks (owner highest). */
const RANK: Record<Role, number> = { owner: 4, editor: 3, contributor: 2, viewer: 1 };

export function atLeast(role: Role | undefined | null, minimum: Role): boolean {
  if (!role) return false;
  return RANK[role] >= RANK[minimum];
}

export class Forbidden extends Error {
  status = 403;
  constructor(message = 'Not allowed') {
    super(message);
  }
}

export function assertPermission(role: Role | undefined | null, permission: Permission): void {
  if (!can(role, permission)) throw new Forbidden(`Missing permission: ${permission}`);
}

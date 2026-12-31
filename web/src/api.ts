import { createClient } from '@supabase/supabase-js';
import type { Session } from '@supabase/supabase-js';

const projectUrl = import.meta.env.VITE_SUPABASE_URL?.trim();
const publicKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY?.trim();
// Capture only a fixed error classification before SDK initialization consumes
// callback state. Never render URL-provided descriptions or infer recovery rights.
const callbackUrl = new URL(window.location.href);
const callbackHash = new URLSearchParams(callbackUrl.hash.slice(1));
const callbackFailed = ['error', 'error_code'].some(key => callbackUrl.searchParams.has(key) || callbackHash.has(key));
export const authCallbackError = callbackFailed
  ? 'This email link is invalid or has expired. Request a new link and try again.'
  : '';
let workspaceOwner: string | null = null;
let recoveryToken: string | null = null;
export function bindWorkspace(session: Session | null) { workspaceOwner = session?.user.id ?? null; }

export const clerkKey = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY?.trim();
type TokenSource = () => Promise<string | null>;
let clerkToken: TokenSource | null = null;
export function connectClerk(source: TokenSource | null) { clerkToken = source; }

function accountClient() {
  if (!projectUrl || !publicKey) return null;
  try {
    if (clerkKey) return createClient(projectUrl, publicKey, {
      accessToken: async () => clerkToken ? clerkToken() : null,
      global: { fetch: (input, init) => fetch(input, { ...init, redirect: 'error' }) },
    });
    return createClient(projectUrl, publicKey, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
      global: { fetch: async (input, init) => {
        // The SDK reads shared storage again inside updateUser. Bind the actual
        // password request to the recovery session even if another tab signed in.
        if (init?.method === 'PUT' && new URL(String(input)).pathname.endsWith('/auth/v1/user')) {
          if (!recoveryToken || workspaceLocked()
              || new Headers(init.headers).get('Authorization') !== `Bearer ${recoveryToken}`) {
            if (recoveryToken) rejectSession(recoveryToken);
            throw new Error('Your session has changed. Open a new password reset link.');
          }
        }
        return fetch(input, { ...init, redirect: 'error' });
      } },
    });
  } catch { return null; }
}
export const supabase = accountClient();
export const authConfigured = Boolean(supabase);
// Carry the rejected token so a late response cannot clear a newer account/session.
export const sessionRejected = new EventTarget();
const lockKey = 'idf-workspace-locked';
export function workspaceLocked() { return sessionStorage.getItem(lockKey) === '1'; }
export function lockWorkspace() { sessionStorage.setItem(lockKey, '1'); }
export function unlockWorkspace(session: Session) {
  sessionStorage.removeItem(lockKey);
  sessionRejected.dispatchEvent(new CustomEvent('signed-in', { detail: session }));
}
function rejectSession(token?: string) {
  sessionRejected.dispatchEvent(new CustomEvent('rejected', { detail: token }));
}
const apiBase = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/$/, '');

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function workspaceSession(owner = workspaceOwner): Promise<Session> {
  const expired = () => new ApiError('Your session has ended. Please sign in again.', 401);
  if (!supabase) throw new ApiError('Account connection is not configured yet.', 503);
  if (!owner || workspaceLocked() || owner !== workspaceOwner) throw expired();
  const { data, error } = await supabase.auth.getSession();
  // Do not let a late lookup from a previous account sign out the next one.
  if (workspaceLocked() || owner !== workspaceOwner) throw expired();
  if (error && (!error.status || error.status >= 500 || error.status === 429)) {
    throw new ApiError('Session refresh is unavailable. Please retry shortly.', error.status || 503);
  }
  if (error || !data.session || data.session.user.id !== owner) {
    rejectSession();
    throw expired();
  }
  return data.session;
}

export async function updateRecoveryPassword(owner: string, password: string) {
  if (!supabase) throw new ApiError('Account connection is not configured yet.', 503);
  const session = await workspaceSession(owner);
  if (recoveryToken) throw new Error('A password update is already in progress.');
  recoveryToken = session.access_token;
  try {
    const { error } = await supabase.auth.updateUser({ password });
    if (error) throw error;
  } finally { recoveryToken = null; }
}

export async function apiFetch(path: string, options: RequestInit = {}, authenticated = true): Promise<Response> {
  const headers = new Headers(options.headers);
  let requestToken: string | undefined;
  const source = clerkToken;
  if (authenticated) {
    if (clerkKey) {
      const token = await source?.();
      if (!token || source !== clerkToken) throw new ApiError('Sign in again to continue.', 401);
      requestToken = token;
    } else requestToken = (await workspaceSession()).access_token;
    headers.set('Authorization', `Bearer ${requestToken}`);
  }
  if (options.body) headers.set('Content-Type', 'application/json');
  let response: Response;
  try { response = await fetch(`${apiBase}/api${path}`, { ...options, headers, cache: 'no-store', redirect: 'error' }); }
  catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError('Unable to reach the search service. Check your connection and try again.', 0);
  }
  if (!response.ok) {
    if (authenticated && response.status === 401) {
      if (!clerkKey) rejectSession(requestToken);
      else if (source === clerkToken) sessionRejected.dispatchEvent(new Event('clerk-rejected'));
    }
    const payload = await response.json().catch(() => null) as { detail?: unknown } | null;
    const structured = payload?.detail && typeof payload.detail === 'object' ? payload.detail as { message?: string } : null;
    const detail = typeof payload?.detail === 'string' ? payload.detail : structured?.message ?? (response.status >= 500 ? 'The backend is temporarily unavailable. Please try again.' : `The request could not be completed (${response.status}).`);
    throw new ApiError(response.status === 401 ? 'Your session has ended. Please sign in again.' : detail, response.status);
  }
  return response;
}

export async function api<T>(path: string, options: RequestInit = {}, authenticated = true): Promise<T> {
  const response = await apiFetch(path, options, authenticated);
  if (response.status === 204) return undefined as T;
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new ApiError('Unexpected response. Check the API origin and path.', 502);
  }
  return response.json() as Promise<T>;
}

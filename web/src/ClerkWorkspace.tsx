import { Component, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { useClerk, useSession } from '@clerk/react';
import { ownerAccessError, verifiedOwner } from './ownerAccess';
import { Workspace } from './App';
import { connectClerk, sessionRejected, supabase } from './api';

export class AccountBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed
      ? <p role="alert">Account services could not load. <a href="/">Reload IDF</a></p>
      : this.props.children;
  }
}

export function ClerkWorkspace() {
  const clerk = useClerk();
  const { isLoaded, session } = useSession();
  const [slow, setSlow] = useState(false);
  const [ready, setReady] = useState('');
  const [failed, setFailed] = useState('');
  const [leaving, setLeaving] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 20000);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    setReady('');
    setFailed('');
    if (!session || leaving) return;
    const controller = new AbortController();
    const current = session;
    const reject = () => { connectClerk(null); setFailed('The API rejected this session. Sign in again or contact support.'); };
    sessionRejected.addEventListener('clerk-rejected', reject);
    connectClerk(() => current.getToken());
    async function authorize() {
      try {
        if (!supabase) throw new Error();
        const { data, error } = await supabase.rpc('idf_current_owner')
          .abortSignal(AbortSignal.any([controller.signal, AbortSignal.timeout(20000)]));
        if (error || !verifiedOwner(data)) {
          if (!controller.signal.aborted) setFailed(ownerAccessError(error?.code));
          return;
        }
        if (!controller.signal.aborted) setReady(current.id);
      } catch {
        if (!controller.signal.aborted) setFailed(ownerAccessError());
      }
    }
    void authorize();
    return () => {
      controller.abort();
      sessionRejected.removeEventListener('clerk-rejected', reject);
      connectClerk(null);
    };
  }, [session, leaving]);
  function logout() {
    setFailed('');
    setLeaving(true);
    connectClerk(null);
    void clerk.signOut({ redirectUrl: '/' }).catch(() => setFailed(ownerAccessError()));
  }
  if (failed && (session || leaving)) return <p role="alert">{leaving ? 'Sign out was not confirmed.' : failed}
    {' '}<a href="/">Retry</a> <button onClick={logout}>Sign out</button></p>;
  if (!isLoaded || leaving || (session && ready !== session.id)) return <p role="status">
    Loading account… {slow && <a href="/">Reload IDF</a>}</p>;
  return <Workspace key={session?.id ?? 'visitor'}
    session={session ? { user: { email: session.user.primaryEmailAddress?.emailAddress } } : null}
    authLoading={false} authError="" onSignOut={logout}
    onAuth={mode => mode === 'signup' ? clerk.openSignUp() : clerk.openSignIn()} />;
}

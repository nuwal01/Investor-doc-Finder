import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { ArrowRight, LockKeyhole, X } from 'lucide-react';
import { supabase, unlockWorkspace, updateRecoveryPassword } from './api';
import { errorMessage } from './types';

export type AuthMode = 'login' | 'signup' | 'reset' | 'update';
const titles: Record<AuthMode, string> = { login: 'Welcome back.', signup: 'Make room for better research.', reset: 'Reset your password.', update: 'Choose a new password.' };
const labels: Record<AuthMode, string> = { login: 'Sign in', signup: 'Create account', reset: 'Send reset link', update: 'Update password' };

export function AuthDialog({ mode, onMode, onClose, recoveryOwner }: {
  mode: AuthMode; onMode: (mode: AuthMode) => void; onClose: () => void; recoveryOwner: string | null;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  useEffect(() => { dialog.current?.showModal(); }, []);
  useEffect(() => { setError(''); setMessage(''); setPassword(''); }, [mode]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!supabase) return;
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        const result = await supabase.auth.signInWithPassword({ email: email.trim(), password });
        if (result.error) throw result.error;
        if (result.data.session) unlockWorkspace(result.data.session);
        onClose();
      } else if (mode === 'signup') {
        const result = await supabase.auth.signUp({ email: email.trim(), password, options: { emailRedirectTo: window.location.origin } });
        if (result.error) throw result.error;
        if (result.data.session) onClose();
        else setMessage('Check your email for a confirmation link, then return here to sign in.');
      } else if (mode === 'reset') {
        const result = await supabase.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${window.location.origin}/?auth=recovery` });
        if (result.error) throw result.error;
        setMessage('If an account exists for that email, a password reset link is on its way.');
      } else {
        if (!recoveryOwner) throw new Error('Open the password reset link from your email to continue.');
        await updateRecoveryPassword(recoveryOwner, password);
        setMessage('Your password has been updated. You can return to your workspace.');
        setPassword('');
        window.history.replaceState({}, '', window.location.pathname);
      }
    } catch (cause) { setError(errorMessage(cause)); }
    finally { setBusy(false); }
  }

  return <dialog ref={dialog} className="auth-dialog" onCancel={onClose} aria-labelledby="auth-title">
    <button className="icon-button dialog-close" onClick={onClose} aria-label="Close account dialog"><X size={20} /></button>
    <div className="auth-mark"><LockKeyhole size={24} /></div>
    <p className="eyebrow">YOUR RESEARCH WORKSPACE</p>
    <h2 id="auth-title">{titles[mode]}</h2>
    <p className="muted">{mode === 'login' || mode === 'signup' ? 'Keep your reports close and your search history private.' : 'A fresh start for your Investor Doc Finder account.'}</p>
    {!supabase ? <div className="notice warning" role="status">Accounts are not connected yet. Configure the public Supabase URL and publishable key in web/.env to enable sign in.</div> :
      <form onSubmit={submit} className="auth-form">
        {mode !== 'update' && <label>Email address<input type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com" /></label>}
        {mode !== 'reset' && <label>{mode === 'update' ? 'New password' : 'Password'}<input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength={mode === 'login' ? 1 : 8} required value={password} onChange={event => setPassword(event.target.value)} placeholder={mode === 'login' ? 'Your password' : 'At least 8 characters'} /></label>}
        {error && <p role="alert" className="notice error">{error}</p>}
        {message && <p role="status" className="notice success">{message}</p>}
        <button className="button primary full-width" disabled={busy || (mode === 'update' && !recoveryOwner)}>{busy ? 'One moment…' : labels[mode]}<ArrowRight size={17} /></button>
      </form>}
    <div className="auth-switch">
      {mode === 'login' && <><button className="text-button" onClick={() => onMode('reset')}>Forgot password?</button><span>New here? <button className="text-button" onClick={() => onMode('signup')}>Create an account</button></span></>}
      {(mode === 'signup' || mode === 'reset') && <button className="text-button" onClick={() => onMode('login')}>Back to sign in</button>}
      {mode === 'update' && <button className="text-button" onClick={onClose}>Return to workspace</button>}
    </div>
  </dialog>;
}

import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { ArrowRight, LockKeyhole, X } from 'lucide-react';
import { supabase, unlockWorkspace, updateRecoveryPassword } from './api';
import { errorMessage } from './types';

let emailRetryAt = 0;

export type AuthMode = 'login' | 'signup' | 'reset' | 'update';
const titles: Record<AuthMode, string> = { login: 'Welcome back.', signup: 'Make room for better research.', reset: 'Reset your password.', update: 'Choose a new password.' };
const labels: Record<AuthMode, string> = { login: 'Sign in', signup: 'Create account', reset: 'Send reset link', update: 'Update password' };

const signupHint = 'Check your email for a confirmation link if this is a new account. Already registered? Sign in or use Forgot password. Signing up again does not change your password.';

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
    if (!supabase || busy) return;
    const emailRequest = mode === 'reset' || mode === 'signup';
    const limited = mode === 'reset' ? 'Too many recovery requests. Wait before requesting another reset link.' : 'Too many requests. Please wait before trying again.';
    if (emailRequest && Date.now() < emailRetryAt) { setMessage(''); setError(limited); return; }
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'login') {
        const result = await supabase.auth.signInWithPassword({ email: email.trim(), password });
        if (result.error) throw result.error;
        if (!result.data.session) throw new Error('No session was returned. Please sign in again.');
        unlockWorkspace(result.data.session);
        onClose();
      } else if (mode === 'signup') {
        const result = await supabase.auth.signUp({ email: email.trim(), password, options: { emailRedirectTo: window.location.origin } });
        if (result.error) throw result.error;
        if (result.data.session) {
          unlockWorkspace(result.data.session);
          onClose();
        } else {
          setPassword('');
          setMessage(signupHint);
        }
      } else if (mode === 'reset') {
        const result = await supabase.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${window.location.origin}/?auth=recovery` });
        if (result.error) throw result.error;
        setMessage('Request accepted. If eligible, check your email for a password reset link.');
      } else {
        if (!recoveryOwner) throw new Error('Open the password reset link from your email to continue.');
        await updateRecoveryPassword(recoveryOwner, password);
        setMessage('Your password has been updated. You can return to your workspace.');
        setPassword('');
        window.history.replaceState({}, '', window.location.pathname);
      }
    } catch (cause) {
      const code = cause && typeof cause === 'object' && 'code' in cause ? cause.code : undefined;
      const detail = errorMessage(cause);
      const status = cause && typeof cause === 'object' && 'status' in cause ? Number(cause.status) : 0;
      if (mode === 'signup' && (code === 'user_already_exists' || code === 'email_exists' || detail === 'User already registered')) {
        setPassword('');
        setMessage(signupHint);
      } else if (code === 'invalid_credentials' || detail === 'Invalid login credentials') {
        setError('Invalid email or password. Try again or use Forgot password.');
      } else if (code === 'email_not_confirmed' || detail === 'Email not confirmed') {
        setError('Confirm your email using the link in your inbox before signing in.');
      } else if (status === 429 || code === 'over_email_send_rate_limit' || code === 'over_request_rate_limit') {
        if (emailRequest) emailRetryAt = Date.now() + 60_000;
        setError(limited);
      } else if (code === 'same_password') setError('Choose a password different from your current password.');
      else if (code === 'weak_password') setError(detail);
      else if (mode === 'update' && (status === 401 || status === 403 || code === 'otp_expired')) setError('This reset link is invalid or expired. Request a new link.');
      else if (status >= 500 || (cause instanceof Error && cause.name === 'AuthRetryableFetchError')) setError('Supabase Auth is unavailable. Please try again shortly.');
      else setError('Unable to complete this account request. Check your details and try again.');
    }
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
    <fieldset disabled={busy} className="auth-switch" style={{ border: 0, padding: 0 }}>
      {mode === 'login' && <><button className="text-button" onClick={() => onMode('reset')}>Forgot password?</button><span>New here? <button className="text-button" onClick={() => onMode('signup')}>Create an account</button></span></>}
      {(mode === 'signup' || mode === 'reset') && <button className="text-button" onClick={() => onMode('login')}>Back to sign in</button>}
      {mode === 'update' && <button className="text-button" onClick={onClose}>Return to workspace</button>}
    </fieldset>
  </dialog>;
}

import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import type { Session } from '@supabase/supabase-js';
import { ArrowRight, ArrowUpRight, Bookmark, CheckCheck, ChevronRight, CircleHelp, Clock3, FileSearch, FileText, FolderOpen, Globe2, History, LoaderCircle, LockKeyhole, LogOut, Search, ShieldCheck, Sparkles, Trash2 } from 'lucide-react';
import { UserButton } from '@clerk/react';
import { clerkKey, api, ApiError, authCallbackError, authConfigured, bindWorkspace, lockWorkspace, sessionRejected, supabase, unlockWorkspace, workspaceLocked } from './api';
import { AuthDialog } from './AuthDialog';
import type { AuthMode } from './AuthDialog';
import { ReportCard } from './ReportCard';
import { SearchProgress } from './SearchProgress';
import { AppliedConstraints, emptyFilterFields, parseFilters, SearchFilters } from './SearchFilters';
import type { FilterFields } from './SearchFilters';
import { checkedTask, displayDate, errorMessage, historyTask, isRunning, outcomeLabels, reportIsVerified, safeLink } from './types';
import type { Health, HistoryItem, Report, SavedItem, Task } from './types';

type View = 'search' | 'saved' | 'history';
const examples = ['RR Kabel 2022 annual report', 'Microsoft latest annual report', 'Infosys FY 2023–2024 annual report'];

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [authMode, setAuthMode] = useState<AuthMode | null>(null);
  const [loading, setLoading] = useState(authConfigured);
  const [authError, setAuthError] = useState(authCallbackError);
  const [recoveryUser, setRecoveryUser] = useState<string | null>(null);
  const currentSession = useRef<Session | null>(null);
  const rejectedToken = useRef<string | null>(null);
  useEffect(() => {
    if (!supabase) return;
    let active = true;
    let eventReceived = false;
    function accept(next: Session | null) {
      bindWorkspace(next);
      currentSession.current = next;
      setSession(next); setLoading(false);
    }
    function rejected(event: Event) {
      const token = (event as CustomEvent<string | undefined>).detail;
      if (token && token !== currentSession.current?.access_token) return;
      rejectedToken.current = currentSession.current?.access_token ?? null;
      lockWorkspace();
      accept(null); setRecoveryUser(null); setAuthMode(null);
      setAuthError('Your session has ended. Please sign in again.');
    }
    sessionRejected.addEventListener('rejected', rejected);
    function signedIn(event: Event) {
      rejectedToken.current = null;
      accept((event as CustomEvent<Session>).detail); setAuthError('');
    }
    sessionRejected.addEventListener('signed-in', signedIn);
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, next) => {
      if (!active) return;
      eventReceived = true;
      if (next && next.access_token === rejectedToken.current) return;
      if (event === 'PASSWORD_RECOVERY' && next) unlockWorkspace(next);
      if (workspaceLocked() && next) { accept(null); return; }
      accept(next);
      setRecoveryUser(previous => previous === next?.user.id ? previous : null);
      if (event === 'PASSWORD_RECOVERY' && next) {
        setRecoveryUser(next.user.id); setAuthMode('update'); setAuthError('');
      } else if (event === 'SIGNED_IN' && !authCallbackError) {
        setAuthError('');
      } else if (!next) { setRecoveryUser(null); setAuthMode(null); }
    });
    void supabase.auth.getSession().then(({ data, error }) => {
      if (!active || eventReceived) return;
      if (error) setAuthError(authCallbackError || 'Unable to restore your session. Please sign in again.');
      accept(error || workspaceLocked() ? null : data.session);
    }).catch(() => {
      if (!active || eventReceived) return;
      setAuthError(authCallbackError || 'Unable to restore your session. Please try again.');
      accept(null);
    });
    return () => { active = false; subscription.unsubscribe(); sessionRejected.removeEventListener('rejected', rejected); sessionRejected.removeEventListener('signed-in', signedIn); };
  }, []);
  async function signOut() {
    if (!supabase) return;
    // Hide private state immediately, including when remote logout is unavailable.
    rejectedToken.current = currentSession.current?.access_token ?? null;
    lockWorkspace();
    bindWorkspace(null);
    currentSession.current = null; setSession(null); setRecoveryUser(null); setAuthMode(null);
    const { error } = await supabase.auth.signOut();
    if (error) setAuthError('Private workspace hidden. Sign out could not be confirmed; please retry when connected.');
    else { setSession(null); setAuthError(''); }
  }
  if (loading) return <p role="status">Loading account...</p>;
  return <>
    <Workspace key={session?.user.id ?? 'visitor'} session={session} authLoading={loading} authError={authError} onAuth={setAuthMode} onSignOut={() => void signOut()} />
    {authMode && <AuthDialog key={`auth:${session?.user.id ?? 'visitor'}`} mode={authMode} onMode={setAuthMode} onClose={() => { setAuthMode(null); setRecoveryUser(null); }} recoveryOwner={session && recoveryUser === session.user.id ? recoveryUser : null} />}
  </>;
}

export function Workspace({ session, authLoading, authError, onAuth, onSignOut }: {
  session: { user: { email?: string } } | null; authLoading: boolean; authError: string; onAuth: (mode: AuthMode) => void; onSignOut: () => void;
}) {
  const [view, setView] = useState<View>('search');
  const [query, setQuery] = useState('');
  const [liveSearch, setLiveSearch] = useState(false);
  const [filters, setFilters] = useState<FilterFields>({ ...emptyFilterFields });
  const [answer, setAnswer] = useState('');
  const [task, setTask] = useState<Task | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState(false);
  const [probe, setProbe] = useState(0);
  const [error, setError] = useState('');
  const [pollUnavailable, setPollUnavailable] = useState(false);
  const [pollRetry, setPollRetry] = useState(0);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [saved, setSaved] = useState<SavedItem[]>([]);
  const [listError, setListError] = useState('');
  const [listLoading, setListLoading] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const searchController = useRef<AbortController | null>(null);
  const searchInput = useRef<HTMLTextAreaElement>(null);
  const busy = submitting || (isRunning(task) && !pollUnavailable);
  const signedIn = Boolean(session);
  const displayEmail = session?.user.email ?? 'Your account';

  useEffect(() => { setPollUnavailable(false); }, [task?.id]);

  useEffect(() => {
    const controller = new AbortController();
    let retry: ReturnType<typeof setTimeout>;
    setHealthError(false);
    setHealth(null);
    async function check(attempt: number) {
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(30000)]);
        const info = await api<Health>('/health', { signal }, false);
        if (info.status !== 'ok' || typeof info.configured?.exa !== 'boolean') throw new Error();
        if (clerkKey && (await api<{status: string}>('/ready', { signal }, false)).status !== 'ready') throw new Error();
        if (!controller.signal.aborted) setHealth(info);
      } catch {
        if (controller.signal.aborted) return;
        if (attempt < 2) retry = setTimeout(() => void check(attempt + 1), 2500 * (attempt + 1));
        else setHealthError(true);
      }
    }
    void check(0);
    return () => { controller.abort(); clearTimeout(retry); };
  }, [probe]);
  useEffect(() => () => searchController.current?.abort(), []);

  useEffect(() => {
    if (!signedIn) return;
    const controller = new AbortController();
    setListLoading(true); setListError('');
    void Promise.all([
      api<HistoryItem[]>('/history', { signal: controller.signal }),
      api<SavedItem[]>('/saved', { signal: controller.signal }),
    ]).then(([nextHistory, nextSaved]) => { setHistory(nextHistory); setSaved(nextSaved); }).catch(cause => {
      if (cause.name !== 'AbortError') setListError('Could not load your private workspace. ' + errorMessage(cause));
    }).finally(() => { if (!controller.signal.aborted) setListLoading(false); });
    return () => controller.abort();
  }, [signedIn, refresh]);

  useEffect(() => {
    if (!task || !isRunning(task)) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let failures = 0;
    const taskId = task.id;
    async function poll() {
      try {
        const next = await api<Task>(`/tasks/${encodeURIComponent(taskId)}`, { signal: controller.signal });
        if (controller.signal.aborted) return;
        failures = 0;
        setError(''); setPollUnavailable(false);
        setTask(checkedTask(next));
        if (isRunning(next)) timer = setTimeout(() => void poll(), 1200);
        else setRefresh(value => value + 1);
      } catch (cause) {
        if (controller.signal.aborted) return;
        const transient = cause instanceof ApiError && [0, 408, 429, 500, 502, 503, 504].includes(cause.status);
        if (transient && ++failures <= 3) {
          setError('Connection interrupted. Rechecking this search; no new search was submitted.');
          timer = setTimeout(() => void poll(), failures * 1000);
        } else {
          setError(`${errorMessage(cause)} The final search outcome is unknown.`);
          setPollUnavailable(true);
        }
      }
    }
    timer = setTimeout(() => void poll(), 700);
    return () => { controller.abort(); clearTimeout(timer); };
  }, [task?.id, task?.status, pollRetry]);

  async function search(value: string) {
    const cleaned = value.trim();
    if (!cleaned || busy) return;
    setQuery(cleaned); setView('search');
    if (authLoading) return;
    if (!session) { onAuth('login'); return; }
    setTask(null); setAnswer(''); setPollUnavailable(false);
    let constraints;
    try { constraints = parseFilters(filters); } catch (cause) { setError(errorMessage(cause)); return; }
    setError(''); setSubmitting(true);
    searchController.current?.abort();
    const controller = new AbortController();
    searchController.current = controller;
    try {
      const next = await api<Task>('/search', { method: 'POST', body: JSON.stringify({ query: cleaned, bypass_report_cache: liveSearch, filters: constraints }), signal: controller.signal });
      if (!controller.signal.aborted) { setTask(checkedTask(next)); if (!isRunning(next)) setRefresh(value => value + 1); }
    } catch (cause) { if (!controller.signal.aborted) setError(errorMessage(cause)); }
    finally { if (!controller.signal.aborted) setSubmitting(false); }
  }
  function submit(event: FormEvent) { event.preventDefault(); void search(query); }
  async function clarify(value: string) {
    if (!task || busy || !value.trim()) return;
    setSubmitting(true); setError('');
    try {
      const next = await api<Task>(`/tasks/${task.id}/clarify`, { method: 'POST', body: JSON.stringify({ answer: value, filters: parseFilters(filters) }) });
      setTask(checkedTask(next)); setQuery(next.query); setAnswer('');
      if (!isRunning(next)) setRefresh(value => value + 1);
    } catch (cause) { setError(errorMessage(cause)); }
    finally { setSubmitting(false); }
  }
  async function toggleSave(report: Report) {
    const alreadySaved = saved.some(item => item.report.id === report.id);
    await api(`/saved/${encodeURIComponent(report.id)}`, { method: alreadySaved ? 'DELETE' : 'PUT' });
    setSaved(current => alreadySaved ? current.filter(item => item.report.id !== report.id) : [...current, { id: report.id, report, created_at: new Date().toISOString() }]);
  }
  async function deleteHistory(item: HistoryItem) {
    setListError('');
    try { await api(`/history/${encodeURIComponent(item.id)}`, { method: 'DELETE' }); setHistory(current => current.filter(entry => entry.id !== item.id)); }
    catch (cause) { setListError(errorMessage(cause)); }
  }
  function newSearch() {
    setView('search');
    if (!busy) { setQuery(''); setAnswer(''); setTask(null); setError(''); }
    setTimeout(() => searchInput.current?.focus(), 0);
  }
  const savedIds = new Set(saved.map(item => item.report.id));
  const searchReady = health?.configured.exa && health.configured.supabase && authConfigured;

  return <div className="app-shell">
    <a className="skip-link" href="#main">Skip to workspace</a>
    <aside className="sidebar" aria-label="Workspace sidebar">
      <button className="brand" onClick={newSearch} aria-label="Investor Doc Finder home"><span className="brand-mark"><FileSearch size={25} strokeWidth={1.6} /></span><span>IDF<span className="brand-name">Investor Doc Finder</span></span></button>
      <button className="new-search" onClick={newSearch}><span>+</span> New search <span className="shortcut">↗</span></button>
      <span className="nav-label">WORKSPACE</span>
      <nav className="main-nav" aria-label="Main navigation">
        <button className={view === 'search' ? 'active' : ''} onClick={() => setView('search')} aria-current={view === 'search' ? 'page' : undefined}><Search size={18} />Find a report<ChevronRight className="nav-chevron" size={14} /></button>
        <button className={view === 'saved' ? 'active' : ''} onClick={() => setView('saved')} aria-current={view === 'saved' ? 'page' : undefined}><Bookmark size={18} />Saved reports{saved.length > 0 && <span className="nav-count">{saved.length}</span>}</button>
        <button className={view === 'history' ? 'active' : ''} onClick={() => setView('history')} aria-current={view === 'history' ? 'page' : undefined}><History size={18} />Search history</button>
      </nav>
      <div className="sidebar-note"><div className="sidebar-note-icon"><ShieldCheck size={20} /></div><strong>Good research starts<br />at the source.</strong><p>Official reports. Checked for the details that matter.</p><span>BUILT FOR YOUR DUE DILIGENCE</span></div>
      <div className="sidebar-bottom"><div className="sidebar-status"><span className={searchReady ? 'status-dot ready' : 'status-dot'} />{searchReady ? 'Search service connected' : healthError ? 'Connection unavailable' : health ? 'Setup incomplete' : 'Connecting to search…'}</div>
        {session ? <div className="account"><span className="avatar">{displayEmail.slice(0, 1).toUpperCase()}</span><span className="account-email">{displayEmail}<small>Personal workspace</small></span><button className="icon-button" aria-label="Sign out" onClick={onSignOut}><LogOut size={17} /></button></div> : <button className="sidebar-signin" onClick={() => onAuth('login')} disabled={authLoading}><LockKeyhole size={16} />{authLoading ? 'Loading account…' : 'Sign in to your workspace'}<ArrowUpRight size={15} /></button>}
      </div>
    </aside>
    <div className="workspace">
      <header className="topbar"><div className="breadcrumb">Workspace <ChevronRight size={13} /><strong>{view === 'search' ? 'Find a report' : view === 'saved' ? 'Saved reports' : 'Search history'}</strong></div>{session && clerkKey && <UserButton />}<span className="topbar-tag"><span />Annual reports, simplified</span>{session ? <button className="top-signout icon-button" aria-label="Sign out" onClick={onSignOut}><LogOut size={17} /></button> : <button disabled={authLoading} className="top-signin text-button" onClick={() => onAuth('login')}>Sign in<ArrowUpRight size={14} /></button>}{!session && clerkKey && <button className="text-button" onClick={() => onAuth('signup')}>Sign up</button>}</header>
      <main id="main" className="main-content">
        {authError && <p className="notice error" role="alert">{authError}</p>}
        {view === 'search' ? <>
          <section className="welcome"><p className="eyebrow"><span className="tiny-line" />LESS SEARCHING. MORE UNDERSTANDING.</p><h1>Your next report,<br /><em>right at your fingertips.</em></h1><p>Tell us what you’re looking for. We’ll find the official annual report<br className="desktop-break" /> and check the details, so you can get straight to the research.</p></section>
          <section className="search-section" aria-label="Find an annual report"><form className="search-box" onSubmit={submit}><label className="sr-only" htmlFor="report-query">What annual report are you looking for?</label><div className="search-input-row"><Search size={23} strokeWidth={1.6} /><textarea ref={searchInput} id="report-query" placeholder="e.g. RR Kabel 2022 annual report" value={query} maxLength={1000} rows={2} onChange={event => setQuery(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void search(query); } }} disabled={busy} /></div><div className="search-box-footer"><span><Sparkles size={14} />Ask in your own words</span><button className="button primary" disabled={!query.trim() || busy || authLoading}>{busy ? <LoaderCircle className="spin" size={16} /> : <ArrowRight size={17} />}{busy ? 'Finding your report' : 'Find report'}</button></div></form><div className="examples"><span>Try a search</span>{examples.map(example => <button key={example} onClick={() => { setQuery(example); searchInput.current?.focus(); }} disabled={busy}>{example}<ArrowUpRight size={12} /></button>)}</div></section>
          <SearchFilters fields={filters} onChange={setFilters} disabled={busy} />
          {(healthError || (health && !searchReady)) && <div className="setup-note"><CircleHelp size={17} /><div><strong>{healthError ? 'Could not confirm search availability' : 'Your workspace is ready to connect'}</strong><p>{healthError ? 'The API may be starting. Check your connection, the API origin and allowed preview origins.' : 'Search and accounts need configured services. No live report search has run in this workspace.'}</p><button className="text-button" onClick={() => setProbe(value => value + 1)}>Retry connection</button><details><summary>Connection details</summary><ul><li>Browser accounts: {authConfigured ? 'configured' : 'needs VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY'}</li>{health && Object.entries(health.configured).map(([name, configured]) => <li key={name}>{name}: {configured ? 'configured' : 'not configured'}</li>)}</ul></details></div></div>}
          <label className="small muted"><input type="checkbox" checked={liveSearch} disabled={busy} onChange={event => setLiveSearch(event.target.checked)} /> Search live sources again</label>
          {error && <p className="notice error" role="alert">{error}</p>}
          {submitting && <div className="progress-panel" role="status"><LoaderCircle className="spin" size={19} />Starting your research…</div>}
          {task && <section className="task-area" aria-label="Search outcome"><div className="section-heading"><h2>{pollUnavailable ? 'Search outcome unknown' : task.report && reportIsVerified(task.report) ? 'Your report is ready' : isRunning(task) ? 'Finding the right source' : outcomeLabels[task.status]}</h2>{task.cache_hit && <span className="badge neutral"><CheckCheck size={13} />From verified catalogue</span>}</div>
            <AppliedConstraints constraints={task.applied_constraints} />
            {Boolean(task.constraint_conflicts?.length) && <div className="notice warning" role="alert"><strong>Resolve conflicting constraints</strong><ul>{task.constraint_conflicts?.map(conflict => <li key={conflict}>{conflict}</li>)}</ul><p>Edit the filters above or your request, then submit again. You can also answer below with a corrected request.</p></div>}
              <SearchProgress task={task} connectionUnavailable={pollUnavailable} />
              {pollUnavailable && <button className="button secondary" onClick={() => { setPollUnavailable(false); setPollRetry(value => value + 1); }}>Check this search again</button>}
            {task.status === 'clarification' && <div className="clarification"><h3>{task.clarification?.question ?? task.message}</h3><p className="muted">Choose an option or reply below to continue your request.</p><div>{task.clarification?.choices?.map(choice => <button className="button secondary" key={choice} disabled={busy} onClick={() => void clarify(choice)}>{choice}<ArrowRight size={15} /></button>)}</div><form onSubmit={event => { event.preventDefault(); void clarify(answer); }}><label htmlFor="clarification-answer">Your answer</label><input id="clarification-answer" value={answer} onChange={event => setAnswer(event.target.value)} maxLength={1000} disabled={busy} /><button className="button primary" disabled={busy || !answer.trim()}>Continue search</button></form></div>}
            {task.report && <ReportCard key={`${task.report.id}:${task.report.sha256}:${reportIsVerified(task.report)}`} report={task.report} saved={savedIds.has(task.report.id)} onSave={toggleSave} authenticated={signedIn} />}
            {!task.report && !isRunning(task) && Boolean(task.official_report_pages?.length) && <aside className="notice" aria-label="Official report pages"><h3>Official report pages</h3><p>You can read the company's report material here. A downloadable annual-report PDF has not been verified.</p>{task.official_report_pages?.filter(page => safeLink(page.url)).map(page => <p key={page.url}><a href={safeLink(page.url)} target="_blank" rel="noopener noreferrer">Open official report page: {page.title}<ArrowUpRight size={14} /></a></p>)}</aside>}
          </section>}
          {!task && !submitting && <section className="how-it-works"><div className="section-heading"><h2>A little less digging. A lot more clarity.</h2><span>HOW IT WORKS</span></div><div className="feature-grid"><Feature icon={<Globe2 size={20} />} number="01" title="Straight to the source" text="We look for the report on the company’s official investor relations pages." /><Feature icon={<ShieldCheck size={20} />} number="02" title="The details, verified" text="Company, reporting year, language, and actual PDF content — checked before delivery." /><Feature icon={<FolderOpen size={20} />} number="03" title="Ready for your research" text="Preview the PDF, download a copy, or save it to your personal collection." /></div><div className="research-note"><div className="note-symbol">“</div><p>The right document is a better<br /><em>place to begin.</em></p><span>YOUR RESEARCH.<br />A CLEARER START.</span></div></section>}
        </> : <section className="library"><p className="eyebrow">YOUR PERSONAL WORKSPACE</p><h1>{view === 'saved' ? 'Keep the important ones.' : 'Pick up where you left off.'}</h1><p className="library-description">{view === 'saved' ? 'Your saved annual reports, together in one place.' : 'Your searches are private and visible only to your account.'}</p>{authLoading ? <p role="status">Loading account…</p> : !session ? <EmptyState icon={<LockKeyhole size={26} />} title={view === 'saved' ? 'A home for your reports' : 'Your research trail starts here'} description="Sign in to keep your reports and search history in your personal workspace." action={<button className="button primary" onClick={() => onAuth('login')}>Sign in<ArrowRight size={16} /></button>} /> : <>{listError && <div className="notice error" role="alert">{listError}<button className="text-button" onClick={() => setRefresh(value => value + 1)}>Try again</button></div>}{listLoading && <p className="muted" role="status">Loading your workspace…</p>}{view === 'saved' ? saved.length ? <div className="saved-list">{saved.map(item => <ReportCard key={`${item.report.id}:${item.report.sha256}:${reportIsVerified(item.report)}`} report={item.report} saved onSave={toggleSave} authenticated={signedIn} />)}</div> : !listLoading && !listError && <EmptyState icon={<Bookmark size={28} />} title="Your next good find belongs here" description="Save a report from any search result. It will be waiting for you here." action={<button className="button primary" onClick={newSearch}>Find a report<ArrowRight size={16} /></button>} /> : history.length ? <div className="history-list">{history.map(item => <article className="history-item" key={item.id}><span className="history-icon"><Clock3 size={19} /></span><button className="history-open" onClick={() => { setView('search'); setError(''); setAnswer(''); setQuery(item.query); setTask(historyTask(item)); }}><strong>{item.query}</strong><span>{displayDate(item.created_at)}<span>·</span>{item.report && !reportIsVerified(item.report) ? 'Revalidation required' : !item.report && item.status === 'completed' ? 'Report unavailable' : outcomeLabels[item.status] ?? item.status}</span></button><button className="icon-button delete-history" onClick={() => void deleteHistory(item)} aria-label={`Delete search: ${item.query}`}><Trash2 size={16} /></button><ChevronRight size={17} /></article>)}</div> : !listLoading && !listError && <EmptyState icon={<History size={28} />} title="A fresh page for your research" description="Your searches will appear here after you find your first report." action={<button className="button primary" onClick={newSearch}>Start a search<ArrowRight size={16} /></button>} />}</>}</section>}
        <footer className="page-footer"><span><FileText size={13} />Investor Doc Finder</span><span>Official sources. Clear evidence. Your research.</span><span className="footer-lock"><LockKeyhole size={12} />Private by design</span></footer>
      </main>
    </div>
  </div>;
}

function Feature({ icon, number, title, text }: { icon: React.ReactNode; number: string; title: string; text: string }) { return <article className="feature"><div className="feature-top"><span className="feature-icon">{icon}</span><span>{number}</span></div><h3>{title}</h3><p>{text}</p></article>; }
function EmptyState({ icon, title, description, action }: { icon: React.ReactNode; title: string; description: string; action: React.ReactNode }) { return <div className="empty-state"><span className="empty-icon">{icon}</span><h2>{title}</h2><p>{description}</p>{action}</div>; }

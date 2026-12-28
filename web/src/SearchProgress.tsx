import { useEffect, useState } from 'react';
import { Check, FileSearch, LoaderCircle } from 'lucide-react';
import { isRunning, outcomeLabels } from './types';
import type { Task } from './types';

function stage(message: string): string | null {
  if (/queued/i.test(message)) return null;
  if (/interpret/i.test(message)) return 'Interpreting the request';
  if (/catalogue|cache|semantic/i.test(message)) return 'Checking the catalogue';
  if (/company.*identity|identif|resolving the company/i.test(message)) return 'Identifying the company';
  if (/PDF|verification|consolidated/i.test(message)) return 'Verifying PDF identity and financial completeness';
  if (/links|official.*page/i.test(message)) return 'Resolving report documents';
  if (/search|source|discovery|provider|connection/i.test(message)) return 'Discovering official sources';
  return null;
}

export function SearchProgress({ task, connectionUnavailable = false }: { task: Task; connectionUnavailable?: boolean }) {
  const running = isRunning(task) && !connectionUnavailable;
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [running, task.id]);
  const start = Date.parse(task.created_at ?? task.progress[0]?.at ?? '');
  const end = running ? now : Date.parse(task.finished_at ?? task.progress.at(-1)?.at ?? '');
  const elapsed = !running && task.elapsed_ms != null ? task.elapsed_ms : end - start;
  const stages = [...new Set(task.progress.filter(step => step.message !== task.message).map(step => stage(step.message)).filter((label): label is string => Boolean(label)))];
  const current = running ? [...task.progress].reverse().map(step => stage(step.message)).find(Boolean) : null;
  return <div className={`progress-panel ${running ? 'in-progress' : ''}`}>
    <div className="progress-title">{running ? <LoaderCircle size={17} className="spin" /> : task.status === 'completed' && task.report ? <Check size={17} /> : <FileSearch size={17} />}
      <strong>{connectionUnavailable ? 'Search outcome unavailable' : task.status === 'pending' ? 'Waiting to start' : running ? current ?? 'Starting research' : outcomeLabels[task.status]}</strong>
      {!connectionUnavailable && Number.isFinite(elapsed) && <span className="small muted">{Math.max(0, elapsed / 1000).toFixed(1)}s elapsed</span>}
    </div>
    {running && <p role="status">{task.progress.at(-1)?.message}</p>}
      {!running && !connectionUnavailable && task.message && <p>{task.message}</p>}
    {stages.length > 0 && <ul aria-label="Search stages" className="search-stages">{stages.map(label => <li key={label}>{label}</li>)}</ul>}
    <details className="search-attempts"><summary>Search details ({task.progress.length} events)</summary>
      <p className="small muted">Request ID: {task.id}</p>
      {task.provider_usage && <p className="small muted">Provider calls: {Object.entries(task.provider_usage).map(([name, count]) => `${name} ${count}`).join(' · ')}. {task.cache_hit ? 'Verified catalogue hit.' : task.recent_outcome_hit ? 'Recent unresolved result reused.' : 'No verified catalogue hit.'}</p>}
      <ol>{task.progress.map((step, index) => <li key={`${step.at}-${index}`}>{step.message}</li>)}</ol>
      {Boolean(task.completed_actions?.length) && <ul>{task.completed_actions?.map((action, index) => <li key={index}>{action.kind}: {action.status} {action.elapsed_ms != null && `(${(action.elapsed_ms / 1000).toFixed(1)}s)`}{action.reason && ` — ${action.reason}`}</li>)}</ul>}
    </details>
  </div>;
}

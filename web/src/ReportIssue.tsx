import { useEffect, useId, useState } from 'react';
import type { FormEvent } from 'react';
import { api } from './api';
import { displayDate, errorMessage } from './types';

const categories = {
  wrong_company: 'Wrong company', wrong_period: 'Wrong reporting period',
  wrong_type: 'Wrong report type', incomplete_financials: 'Missing or incomplete financial statements',
  wrong_language_or_basis: 'Wrong language or reporting basis', broken_pdf: 'Broken PDF or download',
} as const;
type IssueCategory = keyof typeof categories;
interface ReportIssueRow {
  id: string; report_id: string; category: IssueCategory; comment: string | null; created_at: string;
  review_status: 'queued' | 'processing' | 'verified' | 'corrected' | 'quarantined' | 'source_unavailable' | 'needs_review';
  duplicate?: boolean;
}
const statuses: Record<ReportIssueRow['review_status'], string> = {
  queued: 'Queued for review', processing: 'Review in progress', verified: 'Review complete: verification passed',
  corrected: 'Review complete: report corrected', quarantined: 'Review complete: report quarantined',
  source_unavailable: 'Source unavailable; review pending', needs_review: 'Further review needed',
};

export function ReportIssue({ reportId }: { reportId: string }) {
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState<IssueCategory>('wrong_company');
  const [comment, setComment] = useState('');
  const [rows, setRows] = useState<ReportIssueRow[]>([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const helpId = useId();
  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    setLoading(true); setError('');
    void api<ReportIssueRow[]>(`/reports/${encodeURIComponent(reportId)}/issues`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setRows(result); })
      .catch(cause => { if (!controller.signal.aborted) setError(errorMessage(cause)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [open, reportId, refresh]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || loading || comment.length > 2000) return;
    setBusy(true); setError(''); setMessage('');
    try {
      const result = await api<ReportIssueRow>(`/reports/${encodeURIComponent(reportId)}/issues`, { method: 'POST', body: JSON.stringify({ category, comment: comment.trim() }) });
      setRows(current => [result, ...current.filter(row => row.id !== result.id)]);
      setMessage(result.duplicate ? 'This issue was already submitted. Your existing review request is shown below.' : 'Issue received. A review request has been recorded; verification changes require trusted revalidation.');
      setComment('');
    } catch (cause) { setError(errorMessage(cause)); }
    finally { setBusy(false); }
  }
  return <details className="report-issue" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>Report an issue</summary>
    <p id={helpId}>Describe a problem with this report. Only your submissions are shown here. Submitting an issue does not automatically change the shared verification decision.</p>
    <form className="issue-form" onSubmit={event => void submit(event)}>
      <label>Issue reason<select value={category} onChange={event => setCategory(event.target.value as IssueCategory)} disabled={busy}>{Object.entries(categories).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      <label>Optional comment<textarea value={comment} onChange={event => setComment(event.target.value)} maxLength={2000} disabled={busy} aria-describedby={helpId} /></label>
      <span className="small muted">{comment.length}/2000 characters</span>
      <button className="button secondary compact" disabled={busy || loading}>{busy ? 'Submitting…' : 'Submit issue'}</button>
    </form>
    {message && <p className="notice success" role="status">{message}</p>}
    {error && <p className="notice error" role="alert">{error}</p>}
    {loading && <p role="status">Loading your submissions…</p>}
    {!loading && rows.length > 0 && <><h4>Your submissions</h4><ul className="issue-submissions">{rows.map(row => <li key={row.id}><strong>{categories[row.category] ?? 'Report issue'}</strong><p>{statuses[row.review_status] ?? 'Status unavailable'} · {displayDate(row.created_at)}</p>{row.comment && <p>{row.comment}</p>}</li>)}</ul></>}
    <button type="button" className="text-button" disabled={busy || loading} onClick={() => setRefresh(value => value + 1)}>Refresh review status</button>
  </details>;
}

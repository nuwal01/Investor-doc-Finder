import { useEffect, useRef, useState } from 'react';
import { ArrowUpRight, Bookmark, Check, ChevronDown, ChevronUp, Download, FileText, ShieldCheck } from 'lucide-react';
import { apiFetch } from './api';
import { destinationLabel, displayDate, errorMessage, provenanceLabel, reportIsVerified, reportNavigation, safeLink, statementSections } from './types';
import type { Report, SectionDestination } from './types';
import { ReportEvidence } from './ReportEvidence';
import { ReportIssue } from './ReportIssue';

export function ReportCard({ report, saved, onSave, authenticated = false }: { report: Report; saved: boolean; onSave: (report: Report) => Promise<void>; authenticated?: boolean }) {
  const [expanded, setExpanded] = useState(false);
  const [previewUrl, setPreviewUrl] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [destination, setDestination] = useState<{ section: SectionDestination; label: string } | null>(null);
  const navigationStatus = useRef<HTMLDivElement>(null);
  const documentUrl = useRef('');
  const abort = useRef<AbortController | null>(null);
  useEffect(() => () => {
    abort.current?.abort();
    if (documentUrl.current) URL.revokeObjectURL(documentUrl.current);
    documentUrl.current = '';
  }, []);
  const source = safeLink(report.source_page ?? report.pdf_url);
  const verified = reportIsVerified(report);
  const navigation = reportNavigation(report);
  const activePage = destination?.section.physical_page;
  useEffect(() => {
    if (expanded && previewUrl && destination) navigationStatus.current?.focus();
  }, [expanded, previewUrl, destination]);
  const documentType = report.evidence.detected_document_type === 'universal_registration_document' ? 'Universal Registration Document' : 'Annual report';
  const reportingDates = typeof report.evidence.reporting_period_description === 'string' ? report.evidence.reporting_period_description : '';
  let domain = 'Official source';
  if (source) domain = new URL(source).hostname.replace(/^www\./, '');

  async function pdf(action: 'preview' | 'open' | 'download', page?: number) {
    if (action === 'preview' && expanded && page === undefined) { setExpanded(false); return; }
    if (action === 'preview' && previewUrl && expanded && page !== undefined) return;
    // Reserve the tab in the click handler so browsers do not treat it as a popup.
    const tab = action === 'open' ? window.open('about:blank', '_blank') : null;
    if (tab) { tab.opener = null; tab.document.title = 'Loading verified report…'; }
    if (action === 'open' && !tab) { setError('Your browser blocked the new tab. Allow popups for this workspace and try again.'); return; }
    setBusy(action); setError('');
    abort.current = new AbortController();
    const { signal } = abort.current;
    try {
      const query = new URLSearchParams({ download: String(action === 'download'), expected_sha256: report.sha256 });
      const response = await apiFetch(`/reports/${encodeURIComponent(report.id)}/pdf?${query}`, { signal });
      if (response.headers.get('content-type')?.split(';')[0].trim().toLowerCase() !== 'application/pdf') {
        throw new Error('The document service did not return a PDF. Please try again.');
      }
      const bytes = await response.arrayBuffer();
      if (!crypto.subtle) throw new Error('A secure browser connection is required to verify this PDF.');
      const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
      signal.throwIfAborted();
      const hash = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('');
      if (bytes.byteLength < 5 || new TextDecoder().decode(bytes.slice(0, 5)) !== '%PDF-' || hash !== report.sha256) {
        throw new Error('The PDF does not match the verified report. Search again to get a fresh copy.');
      }
      // Fetch and verify every action, retaining only one object URL per revision.
      const url = documentUrl.current ||= URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
      if (action === 'preview') { setPreviewUrl(url); setExpanded(true); }
      if (action === 'open' && tab) tab.location.replace(`${url}${page ? `#page=${page}` : ''}`);
      if (action === 'download') {
        const link = document.createElement('a');
        link.href = url;
        link.download = `${report.company_name}-${report.period}-annual-report.pdf`.replace(/[^a-zA-Z0-9._-]/g, '-');
        document.body.append(link); link.click(); link.remove();
      }
    } catch (cause) {
      tab?.close();
      if (!(cause instanceof DOMException && cause.name === 'AbortError')) setError(`PDF ${action === 'download' ? 'download' : 'delivery'} failed. ${errorMessage(cause)}`);
    } finally { setBusy(''); }
  }

  function navigate(section: SectionDestination, label: string) {
    setDestination({ section, label });
    void pdf('preview', section.physical_page);
  }
  async function toggleSave() {
    setBusy('save'); setError('');
    try { await onSave(report); } catch (cause) { setError(errorMessage(cause)); }
    finally { setBusy(''); }
  }

  return <article className="report-card">
    <div className="report-main">
      <div className="report-cover" aria-hidden="true"><FileText size={26} strokeWidth={1.2} /><span>ANNUAL<br />REPORT</span><strong>{report.period_end_year}</strong><div /></div>
      <div className="report-info">
        <div className="report-meta"><span className="badge verified"><ShieldCheck size={13} />{verified ? 'Verified official PDF' : 'Revalidation required'}</span><span className="small muted">{report.language === 'en' ? 'English' : report.language.toUpperCase()}</span></div>
        <h3>{report.company_name}</h3>
        <p className="period">{documentType} <span>·</span> {report.period}</p>
        {reportingDates && <p className="small muted">{reportingDates}</p>}
        {verified && <p className="small muted">Complete {String(report.evidence.financial_statement_scope)} financial statements · {provenanceLabel(report)}</p>}
        <p className="source-line">{source ? <a href={source} target="_blank" rel="noopener noreferrer">{domain}<ArrowUpRight size={13} /></a> : 'Source link unavailable'}<span>{verified ? 'Verified' : 'Last checked'} {displayDate(report.verified_at)}</span></p>
        <div className="report-actions">
          <button className="button primary compact" onClick={() => void pdf('preview')} disabled={!verified || Boolean(busy)} aria-expanded={expanded}>{expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}{busy === 'preview' ? 'Loading…' : expanded ? 'Hide preview' : 'Preview PDF'}</button>
          <button className="button secondary compact" onClick={() => void pdf('open', activePage)} disabled={!verified || Boolean(busy)}><ArrowUpRight size={16} />{busy === 'open' ? 'Opening…' : 'Open'}</button>
          <button className="button secondary compact" onClick={() => void pdf('download')} disabled={!verified || Boolean(busy)}><Download size={16} />{busy === 'download' ? 'Downloading…' : 'Download'}</button>
          <button className={`button save-button compact ${saved ? 'is-saved' : ''}`} onClick={() => void toggleSave()} disabled={Boolean(busy)} aria-pressed={saved}>{saved ? <Check size={16} /> : <Bookmark size={16} />}{busy === 'save' ? 'Saving…' : saved ? 'Saved' : 'Save'}</button>
        </div>
      </div>
    </div>
    {verified && <nav className="statement-navigation" aria-label="Financial statement pages"><h4>Go to financial statements</h4><ul>{statementSections.map(({ key, label }) => {
      const section = navigation[key];
      return <li key={key}>{section ? <button type="button" className="button secondary compact" disabled={Boolean(busy)} onClick={() => navigate(section, label)}>{label}<span>{destinationLabel(section)} · {section.basis}</span></button> : <span className="unavailable">{label}: page destination unavailable</span>}</li>;
    })}</ul></nav>}
    {destination && expanded && <div className="navigation-status" ref={navigationStatus} tabIndex={-1} aria-label="PDF page destination"><p><strong>{destination.label}</strong> · {destinationLabel(destination.section)} · {destination.section.basis}</p><p>The viewer has been asked to open physical PDF page {activePage}. If it does not move, enter {activePage} in your PDF reader’s page control. Printed page labels may differ.</p><button type="button" className="button secondary compact" disabled={Boolean(busy)} onClick={() => void pdf('open', activePage)}>Open at PDF page {activePage}</button><button type="button" className="button secondary compact" disabled={Boolean(busy)} onClick={() => void pdf('download')}>Download for your PDF reader</button></div>}
    {error && <p className="notice error report-notice" role="alert">{error}</p>}
    {expanded && previewUrl && <div className="pdf-preview"><div className="preview-caption"><FileText size={15} /><span>{report.company_name} · {report.period}</span><span>PDF preview</span></div><iframe key={`${previewUrl}-${activePage ?? 1}`} src={`${previewUrl}${activePage ? `#page=${activePage}` : ''}`} title={`${report.company_name} annual report PDF preview`} /><p className="small muted">If your browser cannot display the preview, use Open or Download above.</p></div>}
    <ReportEvidence report={report} verified={verified} navigation={navigation} onNavigate={navigate} disabled={Boolean(busy)} />
    {authenticated && <ReportIssue reportId={report.id} />}
  </article>;
}

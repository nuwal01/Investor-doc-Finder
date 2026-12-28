import { ShieldCheck } from 'lucide-react';
import type { Report, SectionDestination, StatementSection } from './types';
import { destinationLabel, provenanceLabel, safeLink, statementSections } from './types';

export function ReportEvidence({ report, verified, navigation, onNavigate, disabled }: {
  report: Report; verified: boolean;
  navigation: Partial<Record<StatementSection, SectionDestination>>;
  onNavigate: (destination: SectionDestination, label: string) => void; disabled: boolean;
}) {
  const stored = (key: string) => typeof report.evidence[key] === 'string' ? String(report.evidence[key]) : 'Not recorded';
  const source = safeLink(report.source_page);
  const pdf = safeLink(report.pdf_url);
  const timestamp = new Date(report.verified_at);
  return <details className="evidence">
    <summary><ShieldCheck size={14} />{verified ? 'Why this report is verified' : 'Verification status'}</summary>
    {!verified ? <p>This older or quarantined record must pass current verification. Search again to revalidate it; your saved relationship is preserved.</p> : <>
      <dl className="evidence-summary">
        <dt>Company</dt><dd>{report.company_name}</dd>
        <dt>Reporting period</dt><dd>{stored('reporting_period_description')}</dd>
        <dt>Document title</dt><dd>{stored('detected_document_title')}</dd>
        <dt>Language</dt><dd>{report.language.toUpperCase()}</dd>
        <dt>Financial statements</dt><dd>{stored('financial_statement_scope')}</dd>
        <dt>Source provenance</dt><dd>{provenanceLabel(report)}</dd>
        <dt>Original links</dt><dd>{source ? <a href={source} target="_blank" rel="noopener noreferrer">Source page</a> : 'Source page unavailable'}{pdf && <> · <a href={pdf} target="_blank" rel="noopener noreferrer">Original PDF</a></>}</dd>
        <dt>Verified</dt><dd>{Number.isNaN(timestamp.valueOf()) ? 'Timestamp unavailable' : <time dateTime={report.verified_at}>{timestamp.toLocaleString()}</time>}</dd>
      </dl>
      <p>Pages below identify inspected financial content. Physical PDF pages include covers and filing letters; printed labels can differ. Evidence page ranges do not claim the full length of a section.</p>
      <ul className="evidence-pages">{statementSections.map(({ key, label }) => {
        const destination = navigation[key];
        return <li key={key}><strong>{label}: </strong>{destination ? destination.physical_pages.map((page, index) => <span key={page}>
          {index > 0 && ' · '}<button type="button" className="text-button" disabled={disabled} onClick={() => onNavigate({ ...destination, physical_page: page }, label)}>{destinationLabel(destination, page)}</button>
        </span>) : <span>Page destination unavailable</span>}</li>;
      })}</ul>
      {report.evidence.evidence_schema_version !== 'idf-evidence-v1' && <p>Page navigation requires bounded revalidation of this older evidence record.</p>}
    </>}
  </details>;
}

export interface Report {
  id: string;
  verification_current?: boolean;
  company_id: string;
  company_name: string;
  report_type: 'annual_report';
  period: string;
  period_end_year: number;
  language: string;
  pdf_url: string;
  sha256: string;
  source_page: string | null;
  verified_at: string;
  evidence: Record<string, unknown>;
}

export interface SearchFilters {
  country?: string;
  language?: string;
  period_start_year?: number;
  period_end_year?: number;
  financial_scope?: 'prefer_consolidated' | 'consolidated' | 'standalone';
}
export type StatementSection = 'balance_sheet' | 'income_statement' | 'cash_flows' | 'notes' | 'audit_opinion';
export interface SectionDestination {
  physical_page: number;
  physical_pages: number[];
  physical_range: [number, number];
  printed_labels: Record<string, string>;
  spread_side?: 'left' | 'right';
  basis: 'consolidated' | 'standalone';
  title: string;
  range_complete: boolean;
}
export const statementSections: { key: StatementSection; label: string }[] = [
  { key: 'balance_sheet', label: 'Balance Sheet / Financial Position' },
  { key: 'income_statement', label: 'P&L / Income Statement' },
  { key: 'cash_flows', label: 'Cash Flow Statement' },
  { key: 'notes', label: 'Notes to the Financial Statements' },
  { key: 'audit_opinion', label: 'Independent Auditor’s Report' },
];
export function reportNavigation(report: Report): Partial<Record<StatementSection, SectionDestination>> {
  if (!reportIsVerified(report) || report.evidence.evidence_schema_version !== 'idf-evidence-v1') return {};
  const source = report.evidence.navigation;
  if (!source || typeof source !== 'object') return {};
  const accepted: Partial<Record<StatementSection, SectionDestination>> = {};
  for (const { key } of statementSections) {
    const item = (source as Record<string, unknown>)[key] as SectionDestination | undefined;
    if (!item || item.basis !== report.evidence.financial_statement_scope
      || !Number.isSafeInteger(item.physical_page) || item.physical_page < 1
      || !Array.isArray(item.physical_pages) || !item.physical_pages.includes(item.physical_page)
      || !item.physical_pages.every(page => Number.isSafeInteger(page) && page > 0)
      || !Array.isArray(item.physical_range) || item.physical_range.length !== 2
      || !item.physical_range.every(page => Number.isSafeInteger(page) && page > 0)
      || item.physical_range[0] > item.physical_page || item.physical_range[1] < item.physical_page) continue;
    accepted[key] = item;
  }
  return accepted;
}
export function destinationLabel(destination: SectionDestination, page = destination.physical_page): string {
  const printed = destination.printed_labels?.[String(page)];
  return `PDF page ${page}${printed ? ` · printed ${printed}` : ''}${destination.spread_side ? ` · ${destination.spread_side} half` : ''}`;
}
export function provenanceLabel(report: Report): string {
  const provenance = report.evidence.official_provenance as { kind?: string; publisher_relation?: string } | undefined;
  const labels: Record<string, string> = {
    official_domain: 'Company published', official_page_link: 'Officially linked external host',
    company_domain: 'Company published', official_link: 'Officially linked external host',
    company_published: 'Company published', officially_linked_host: 'Officially linked external host',
    exchange_filed: 'Verified exchange filing', regulator_filed: 'Verified regulator filing',
  };
  return labels[provenance?.publisher_relation ?? ''] ?? labels[provenance?.kind ?? ''] ?? 'Source provenance not recorded';
}

export type TaskStatus = 'pending' | 'running' | 'completed' | 'clarification' | 'not_found' | 'could_not_verify' | 'source_unavailable' | 'provider_limit' | 'limit_reached' | 'configuration_error' | 'failed';
export interface Task {
  id: string;
  status: TaskStatus;
  query: string;
  progress: { message: string; at: string }[];
  report: Report | null;
  clarification: { question: string; choices: string[] } | null;
  message: string;
  cache_hit: boolean;
  recent_outcome_hit?: boolean;
  retry_after_seconds?: number | null;
  filters?: SearchFilters;
  applied_constraints?: SearchFilters;
  constraint_conflicts?: string[];
  official_report_pages?: { url: string; title: string }[];
  non_pdf_downloads?: { url: string; format: string }[];
  created_at?: string;
  finished_at?: string | null;
  elapsed_ms?: number | null;
  provider_usage?: Record<string, number>;
  completed_actions?: { kind: string; status: string; elapsed_ms?: number; reason?: string }[];
}
export interface HistoryItem { id: string; query: string; status: TaskStatus; created_at: string; report: Report | null }
export interface SavedItem { id: string; report: Report; created_at: string }
export interface Health { status: string; mode: string; configured: Record<string, boolean> }

export function reportIsVerified(report: Report): boolean {
  return report.verification_current !== false && report.report_type === 'annual_report'
    && typeof report.sha256 === 'string' && /^[0-9a-f]{64}$/.test(report.sha256)
    && report.evidence.verification_version === 'idf-pdf-v9' && report.evidence.full_report === true
    && report.evidence.complete_financial_statements === true
    && ['consolidated', 'standalone'].includes(String(report.evidence.financial_statement_scope))
    && !report.evidence.quarantined
    && ['annual_report', 'universal_registration_document'].includes(String(report.evidence.detected_document_type));
}

export function checkedTask(task: Task): Task {
  if (task.status !== 'completed' || (task.report && reportIsVerified(task.report))) return task;
  return { ...task, cache_hit: false, status: 'could_not_verify',
    message: 'This report needs current verification. Search again to revalidate it.' };
}

export function historyTask(item: HistoryItem): Task | null {
  if (!item.report) return null;
  const verified = reportIsVerified(item.report);
  return { id: item.id, query: item.query, report: item.report, status: verified ? 'completed' : 'could_not_verify',
    progress: [], message: verified ? 'Opened from your private search history.' : 'This report needs current verification. Search again to revalidate it.',
    clarification: null, cache_hit: verified };
}

export const outcomeLabels: Record<TaskStatus, string> = {
  pending: 'Queued', running: 'Researching', completed: 'Verified', clarification: 'A quick clarification',
  not_found: 'No report found', could_not_verify: 'Could not verify', source_unavailable: 'Source unavailable',
  provider_limit: 'Search provider limit', limit_reached: 'Research limit reached',
  configuration_error: 'Search is not configured', failed: 'Search interrupted',
};

export function isRunning(task: Task | null): boolean { return task?.status === 'pending' || task?.status === 'running'; }
export function errorMessage(error: unknown): string { return error instanceof Error ? error.message : 'Something went wrong. Please try again.'; }
export function displayDate(date: string): string {
  const parsed = new Date(date);
  return Number.isNaN(parsed.valueOf()) ? 'Date unavailable' : new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' }).format(parsed);
}
export function safeLink(value: string | null): string | undefined {
  try { const url = new URL(value ?? ''); return ['https:', 'http:'].includes(url.protocol) ? url.href : undefined; }
  catch { return undefined; }
}

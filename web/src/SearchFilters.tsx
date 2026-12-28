import type { SearchFilters as Constraints } from './types';

export interface FilterFields {
  country: string;
  language: string;
  period: string;
  financial_scope: '' | NonNullable<Constraints['financial_scope']>;
}
export const emptyFilterFields: FilterFields = { country: '', language: '', period: '', financial_scope: '' };
const countries = [['IN', 'India'], ['GB', 'United Kingdom'], ['US', 'United States'], ['CA', 'Canada'], ['FR', 'France'], ['DE', 'Germany'], ['JP', 'Japan'], ['TR', 'Türkiye'], ['SA', 'Saudi Arabia'], ['AE', 'United Arab Emirates'], ['AU', 'Australia'], ['CH', 'Switzerland'], ['NL', 'Netherlands'], ['CN', 'China'], ['SG', 'Singapore']];
const languages = [['en', 'English'], ['fr', 'French'], ['de', 'German'], ['ja', 'Japanese'], ['ar', 'Arabic'], ['tr', 'Turkish'], ['hi', 'Hindi'], ['zh', 'Chinese'], ['es', 'Spanish'], ['pt', 'Portuguese'], ['ko', 'Korean']];

export function parseFilters(fields: FilterFields): Constraints {
  const filters: Constraints = {};
  const country = fields.country.trim().toUpperCase();
  const language = fields.language.trim().toLowerCase();
  if (country && !/^[A-Z]{2}$/.test(country)) throw new Error('Enter a two-letter country code, such as IN or GB.');
  if (language && !/^[a-z]{2}$/.test(language)) throw new Error('Enter a two-letter language code, such as en or ja.');
  if (country) filters.country = country;
  if (language) filters.language = language;
  if (fields.financial_scope) filters.financial_scope = fields.financial_scope;
  if (fields.period.trim()) {
    const match = fields.period.trim().match(/^((?:19|20)\d{2})(?:\s*[-–—/]\s*((?:19|20)\d{2}))?$/);
    if (!match) throw new Error('Enter a year such as 2024 or a consecutive financial year such as 2023–2024.');
    const first = Number(match[1]); const last = Number(match[2] ?? match[1]);
    if (match[2] && last !== first + 1) throw new Error('The reporting period must be one year or two consecutive years.');
    if (match[2]) filters.period_start_year = first;
    filters.period_end_year = last;
  }
  return filters;
}

export function SearchFilters({ fields, onChange, disabled }: {
  fields: FilterFields; onChange: (fields: FilterFields) => void; disabled: boolean;
}) {
  const active = Object.values(fields).filter(Boolean).length;
  function update(key: keyof FilterFields, value: string) { onChange({ ...fields, [key]: value }); }
  return <details className="search-filters">
    <summary>Optional filters{active ? ` (${active})` : ''}</summary>
    <p className="small muted" id="country-meaning">Country means the company’s incorporation or domicile, not its exchange, currency or report language.</p>
    <div className="filter-grid">
      <label>Company country / jurisdiction
        <input value={fields.country} onChange={event => update('country', event.target.value)} disabled={disabled} list="idf-country-codes" maxLength={2} placeholder="Any · e.g. IN" aria-describedby="country-meaning" autoComplete="off" />
      </label>
      <datalist id="idf-country-codes">{countries.map(([code, name]) => <option key={code} value={code}>{name}</option>)}</datalist>
      <label>Report language
        <input value={fields.language} onChange={event => update('language', event.target.value)} disabled={disabled} list="idf-language-codes" maxLength={2} placeholder="Any · e.g. en" autoComplete="off" />
      </label>
      <datalist id="idf-language-codes">{languages.map(([code, name]) => <option key={code} value={code}>{name}</option>)}</datalist>
      <label>Financial year / reporting period
        <input value={fields.period} onChange={event => update('period', event.target.value)} disabled={disabled} maxLength={11} placeholder="e.g. 2024 or 2023–2024" aria-describedby="period-meaning" />
      </label>
      <label>Financial statements
        <select value={fields.financial_scope} onChange={event => update('financial_scope', event.target.value)} disabled={disabled}>
          <option value="">Default: prefer consolidated</option><option value="prefer_consolidated">Prefer consolidated</option><option value="consolidated">Consolidated only</option><option value="standalone">Standalone only</option>
        </select>
      </label>
    </div>
    <p className="small muted" id="period-meaning">A year uses the issuer’s financial calendar. The verified result shows the actual reporting dates. A conflict with your request requires clarification.</p>
    {active > 0 && <button type="button" className="text-button" disabled={disabled} onClick={() => onChange({ ...emptyFilterFields })}>Clear filters</button>}
  </details>;
}

function displayCode(code: string, kind: 'region' | 'language'): string {
  try { return new Intl.DisplayNames(['en'], { type: kind }).of(code) ?? code; } catch { return code; }
}
export function AppliedConstraints({ constraints }: { constraints?: Constraints }) {
  if (!constraints || !Object.values(constraints).some(value => value !== undefined && value !== '')) return null;
  const start = constraints.period_start_year; const end = constraints.period_end_year;
  const scope = constraints.financial_scope;
  return <div className="applied-constraints" aria-label="Applied search constraints"><strong>Applied constraints</strong><ul>
    {constraints.country && <li>Company jurisdiction: {displayCode(constraints.country, 'region')} ({constraints.country})</li>}
    {constraints.language && <li>Language: {displayCode(constraints.language, 'language')}</li>}
    {(start || end) && <li>Reporting year: {start && end && start !== end ? `${start}–${end}` : end ?? start}</li>}
    {scope && <li>Statements: {scope === 'prefer_consolidated' ? 'prefer consolidated' : `${scope} only`}</li>}
  </ul></div>;
}

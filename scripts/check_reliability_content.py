"""Check observed downloaded PDFs independently of discovery and result cards."""
import json
from pathlib import Path

from src.agent.state import Company, ReportRequest
from src.config.settings import Settings
from src.tools.fetcher import SafeFetcher
from src.tools.verifier import PdfVerifier

rows = []
for name, company, year in [('sage', 'The Sage Group plc', 2023), ('next', 'NEXT plc', 2024),
                            ('tesco-direct', 'Tesco plc', 2024), ('unilever-direct', 'Unilever plc', 2023),
                            ('infosys-direct', 'Infosys Ltd', 2024)]:
    row = {'name': name}
    try:
        evidence = PdfVerifier(SafeFetcher(Settings()))._verify_content(Path(f'.local/reliability-{name}.pdf').read_bytes(),
            Company(name=company), ReportRequest(company_query=company, period_end_year=year))
        row['evidence'] = evidence
        print(json.dumps({'name': name, 'period': evidence['period'], 'end': evidence.get('reporting_period_end_date'),
                          'sections': {key: value['page'] for key, value in evidence['financial_sections'].items()}}), flush=True)
    except Exception as exc:
        row['error'] = str(exc)
        print(json.dumps(row), flush=True)
    rows.append(row)
Path('.local/reliability-content.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')

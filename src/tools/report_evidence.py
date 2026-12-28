"""Additive navigation schema derived only from verified physical-page evidence."""
EVIDENCE_SCHEMA_VERSION = 'idf-evidence-v1'
SECTION_TITLES = {'balance_sheet': 'Balance Sheet / Statement of Financial Position',
                  'income_statement': 'P&L / Income Statement', 'cash_flows': 'Cash Flow Statement',
                  'notes': 'Notes to the Financial Statements', 'audit_opinion': "Independent Auditor's Report"}


def navigation_evidence(classification, page_count, page_labels):
    navigation = {}
    basis = classification.get('financial_statement_scope')
    for key, title in SECTION_TITLES.items():
        section = classification.get('financial_sections', {}).get(key, {})
        pages = section.get('pages') or [section.get('page')]
        if (basis not in {'consolidated', 'standalone'} or section.get('scope') not in {None, basis}
                or not pages or any(type(page) is not int or not 1 <= page <= page_count for page in pages)):
            continue
        pages = sorted(set(pages))
        if section.get('page', pages[0]) not in pages:
            continue
        navigation[key] = {'title': title, 'physical_page': section.get('page', pages[0]),
            'physical_pages': pages, 'physical_range': [min(pages), max(pages)],
            'printed_labels': {str(page): page_labels[page-1] for page in pages
                               if page <= len(page_labels) and page_labels[page-1]},
            'spread_side': section.get('spread_side'), 'basis': basis, 'range_complete': False}
    return {'evidence_schema_version': EVIDENCE_SCHEMA_VERSION, 'navigation': navigation,
            'page_numbering': 'Physical PDF pages are one-based. Printed labels are separately read from PDF page-label metadata when present. Ranges contain verified evidence pages, not an inferred complete section.'}

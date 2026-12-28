"""OCR infrastructure failure cannot certify or condemn unreadable financial content."""
import pymupdf
import pytest

from src.agent.state import Company, ReportRequest
from src.tools.errors import ProviderError, VerificationError
from tests.test_tools import pdf_bytes, verifier_for


@pytest.mark.parametrize('attempted', [True, False])
def test_missing_audit_after_unavailable_ocr_is_not_content_evidence(monkeypatch, attempted):
    import src.tools.verifier as module
    with pymupdf.open(stream=pdf_bytes(), filetype='pdf') as document:
        document.delete_page(85)  # Actual audit; the other financial statements remain intact.
        data = document.tobytes()
    monkeypatch.setattr(module, 'recover_pdf_text', lambda *args: ({}, {
        'method': 'unavailable', 'pages': [], 'attempted_pages': [86] if attempted else []}))
    verifier, _ = verifier_for(data)
    error = ProviderError if attempted else VerificationError
    with pytest.raises(error) as caught:
        verifier._verify_content(data, Company(name='Acme Industries'),
                                 ReportRequest(company_query='Acme Industries', period_end_year=2022))
    assert caught.value.code == ('source_unavailable' if attempted else 'could_not_verify')


def test_ocr_unavailable_does_not_hide_wrong_document_type(monkeypatch):
    import src.tools.verifier as module
    monkeypatch.setattr(module, 'recover_pdf_text', lambda *args: ({}, {
        'method': 'unavailable', 'pages': [], 'attempted_pages': [1]}))
    data = pdf_bytes(heading='Sustainability report')
    verifier, _ = verifier_for(data)
    with pytest.raises(VerificationError, match='Wrong document type'):
        verifier._verify_content(data, Company(name='Acme Industries'),
                                 ReportRequest(company_query='Acme Industries', period_end_year=2022))


@pytest.mark.parametrize('evidence', [
    {'method': 'unavailable', 'required_pages': [86], 'attempted_pages': []},
    {'method': 'Tesseract', 'required_pages': [86], 'unresolved_pages': [86]},
])
def test_missing_engine_or_unreadable_ocr_cannot_condemn_audit(monkeypatch, evidence):
    import src.tools.verifier as module
    with pymupdf.open(stream=pdf_bytes(), filetype='pdf') as document:
        document.delete_page(85)
        data = document.tobytes()
    monkeypatch.setattr(module, 'recover_pdf_text', lambda *args: ({}, evidence))
    verifier, _ = verifier_for(data)
    with pytest.raises(ProviderError) as caught:
        verifier._verify_content(data, Company(name='Acme Industries'),
                                 ReportRequest(company_query='Acme Industries', period_end_year=2022))
    assert not isinstance(caught.value, VerificationError) and caught.value.code == 'source_unavailable'


def test_readable_but_inadequate_recovery_remains_content_rejection(monkeypatch):
    import src.tools.verifier as module
    with pymupdf.open(stream=pdf_bytes(), filetype='pdf') as document:
        document.delete_page(85)
        data = document.tobytes()
    monkeypatch.setattr(module, 'recover_pdf_text', lambda *args: ({85: 'The company reviews its business. ' * 40},
        {'method': 'Tesseract', 'required_pages': [86], 'pages': [86], 'unresolved_pages': []}))
    verifier, _ = verifier_for(data)
    with pytest.raises(VerificationError, match='audit_opinion'):
        verifier._verify_content(data, Company(name='Acme Industries'),
                                 ReportRequest(company_query='Acme Industries', period_end_year=2022))


def test_recovered_audit_must_still_pass_complete_financial_verification(monkeypatch):
    import src.tools.verifier as module
    with pymupdf.open(stream=pdf_bytes(), filetype='pdf') as document:
        audit_text = document[85].get_text()
        document[85].add_redact_annot(document[85].rect)
        document[85].apply_redactions()
        data = document.tobytes()
    monkeypatch.setattr(module, 'recover_pdf_text', lambda *args: ({85: audit_text},
        {'method': 'Tesseract', 'required_pages': [86], 'pages': [86], 'unresolved_pages': []}))
    verifier, _ = verifier_for(data)
    evidence = verifier._verify_content(data, Company(name='Acme Industries'),
        ReportRequest(company_query='Acme Industries', period_end_year=2022))
    assert evidence['complete_financial_statements']
    assert evidence['financial_sections']['audit_opinion']['page'] == 86

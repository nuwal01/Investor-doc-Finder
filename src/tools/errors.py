"""Sanitized failures exposed to the controller without provider response bodies."""


class ProviderError(RuntimeError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class TransientSourceError(ProviderError):
    """A connection failure eligible for the controller's bounded retry."""
    retryable = True

    def __init__(self):
        super().__init__('source_unavailable', 'The source could not be downloaded within the connection limits.')


class VerificationError(RuntimeError):
    def __init__(self, message: str, code: str = "could_not_verify"):
        self.code = code
        self.reason_code = next((value for prefix, value in {
            'Wrong document type:': 'wrong_document_type', 'Incomplete annual report:': 'financial_sections_missing',
            'Report extract:': 'report_extract', "The PDF's opening": 'issuer_mismatch',
            "The PDF's reporting period": 'period_mismatch', 'The PDF does not establish the requested fiscal': 'period_mismatch',
            "The PDF's content language": 'language_mismatch', 'The PDF does not establish the requested issuer': 'jurisdiction_unverified',
            'The PDF cover': 'document_identity_unverified', 'The official company page': 'official_link_missing',
            'The PDF needs a link': 'provenance_unverified', 'The PDF redirected': 'redirect_provenance_unverified',
            'The document URL returned HTML': 'html_instead_of_pdf',
        }.items() if message.startswith(prefix)), 'pdf_verification_failed')
        super().__init__(message)


class NonPdfDocument(VerificationError):
    def __init__(self, document_format: str):
        self.document_format = document_format
        super().__init__(f"The official download contains {document_format} bytes, not a PDF. No annual-report PDF was verified from this download.")


class StaleDocument(VerificationError):
    """A former document route now serves HTML; inspect it within the same budget."""
    def __init__(self, url):
        self.html_url = url
        super().__init__('The document URL returned HTML instead of PDF bytes; the stale route is not a verified report.')

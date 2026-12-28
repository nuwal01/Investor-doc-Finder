"""Document identity is detected from the artifact, never copied from the request."""
import re
from datetime import datetime, timezone

from src.tools.errors import VerificationError
from src.tools.financial_content import financial_sections

VERIFICATION_VERSION = "idf-pdf-v9"
ANNUAL_TITLE = r"(?:annual\s+(?:integrated\s+)?report(?:s)?(?:\s+(?:and|&)\s+accounts)?|integrated\s+(?:annual\s+)?report|universal\s+registration\s+document|rapport\s+annuel|annual\s+financial\s+report|form\s+10\s*[-\u2010-\u2014]?\s*k\b)"
WRONG_TITLE = r"(?:sustainability\s+report|(?:ESG|CSR|BRSR)\s+(?:report|extract)|business\s+responsibility\s+and\s+sustainability\s+report|interim\s+(?:report|results)|half[- ]year(?:ly)?\s+(?:report|results)|(?:results|investor)\s+presentation|(?:preliminary|full[- ]year)\s+results|(?:report\s+)?extract)"
ANNUAL_TITLE += r"|form\s+20[- ]?f\b|faaliyet\s+raporu|التقرير\s+السنوي|有\s*価\s*証\s*券\s*報\s*告\s*書"
ANNUAL_TITLE += r"|annual\s+financial\s+statements\b"
WRONG_TITLE += r"|sürdürülebilirlik\s+raporu|تقرير\s+الاستدامة|サステナビリティレポート|半期報告書"
WRONG_TITLE += r"|\b(?:extracts?|excerpts?|quarterly\s+(?:reports?|results))\b"
SUBTITLE_SEPARATOR = re.compile(
    r"[\s:|,./()\[\]–—-]*(?:(?:FY\s*)?(?:19|20)\d{2}(?:\s*[-–—/]\s*(?:\d{4}|\d{2}))?)?"
    r"[\s:|,./()\[\]–—-]*", re.I,
)


def _wrong_cover_title(cover, title):
    wrong = re.search(WRONG_TITLE, cover, re.I)
    if not wrong or not title or wrong.start() < title.start():
        return wrong
    # A conflicting subtitle can follow the annual heading and fiscal year.
    # Keep later narrative references and section headings out of this decision.
    subtitle = SUBTITLE_SEPARATOR.match(cover, title.end()).end()
    return re.match(r"(?:" + WRONG_TITLE + r")\b", cover[subtitle:], re.I)


def _stored_title_conflicts(evidence):
    cover = evidence.get("detected_document_title", "")
    if not isinstance(cover, str):
        return True
    return bool(_wrong_cover_title(cover, re.search(ANNUAL_TITLE, cover, re.I)))


def current_verification(evidence: dict) -> bool:
    return (isinstance(evidence, dict) and evidence.get("verification_version") == VERIFICATION_VERSION
            and evidence.get("detected_document_type") in ("annual_report", "universal_registration_document")
            and evidence.get("full_report") is True and evidence.get("complete_financial_statements") is True
            and evidence.get("financial_statement_scope") in ("consolidated", "standalone")
            and not _stored_title_conflicts(evidence)
            and not evidence.get("quarantined"))


def delivery_verified(evidence: dict, verified_at: datetime | str | None) -> bool:
    """The Unix epoch marks an invalidated revision. Ordinary age alone does not revoke delivery."""
    if isinstance(verified_at, str):
        try:
            verified_at = datetime.fromisoformat(verified_at)
        except ValueError:
            return False
    if not isinstance(verified_at, datetime):
        return False
    if verified_at.tzinfo is None:
        verified_at = verified_at.replace(tzinfo=timezone.utc)
    return verified_at != datetime(1970, 1, 1, tzinfo=timezone.utc) and current_verification(evidence)


def document_identity(pages: list[str], link_context: dict | None = None, *, expected_year=None, company=None,
                      preference="prefer_consolidated") -> dict:
    cover_index = 0
    opening = re.sub(r"\s+", " ", pages[0]).strip()
    wrapper = bool(re.search(r"submission\s+of\s+(?:the\s+)?annual\s+report", opening, re.I)
                   and re.search(r"enclos(?:ed|e|ure)", opening, re.I))
    if wrapper:
        for index in range(1, min(4, len(pages))):
            candidate = re.sub(r"\s+", " ", pages[index]).strip()
            title = re.search(ANNUAL_TITLE, candidate, re.I)
            if title and title.start() < 300 and len(candidate) < 3500:
                cover_index = index
                break
        if not cover_index:
            raise VerificationError("Incomplete annual report: a submission letter without an identifiable enclosed full report is insufficient.")
    cover = re.sub(r"\s+", " ", pages[cover_index]).strip()
    title = re.search(ANNUAL_TITLE, cover, re.I)
    if (title and re.fullmatch(r'annual\s+financial\s+statements', title.group(), re.I)
            and not re.search(r'(?im)^\s*annual\s+financial\s+statements\b', pages[cover_index][:650])):
        # Narrative mentions of annual financial statements do not establish a title.
        title = None
    wrong = _wrong_cover_title(cover, title)
    context = link_context or {}
    label = context.get("anchor_text", "") + " " + context.get("row_text", "")
    if title and (title.start() > 600 or re.match(r"(?:consolidated\s+)?financial\s+statements\b", cover, re.I)):
        raise VerificationError("Report extract: the opening page is section content with an annual-report running title, not a report cover.")
    # Section headings elsewhere in an annual report are not exclusion evidence.
    if wrong:
        raise VerificationError(f"Wrong document type: cover identifies {wrong.group(0)}; a full annual report is required.")
    if re.search(r"\b(?:extract|excerpt|CSR\s+extract|corporate\s+governance\s+extract)\b", label, re.I):
        raise VerificationError("Report extract: the official link identifies only part of the annual report.")
    annual_link = re.search(ANNUAL_TITLE, label, re.I) or re.fullmatch(r"\s*annual\s*", context.get("anchor_text", ""), re.I)
    contextual_annual = (not title and not wrong and annual_link
                         and re.search(r"\breport\b.{0,35}\b(?:19|20)\d{2}\b", cover, re.I))
    if not title and not contextual_annual:
        if not wrong and re.search(r"\breport\b.{0,35}\b(?:19|20)\d{2}\b", cover, re.I):
            raise VerificationError("The PDF cover requires an official annual-report link label before its full financial content can qualify.")
        raise VerificationError("The PDF cover does not identify a full annual report or Universal Registration Document.")
    financial_evidence = financial_sections(pages, expected_year, company, preference)
    title_evidence = title.group(0) if title else cover
    kind = "universal_registration_document" if "universal" in title_evidence.lower() else "annual_report"
    return {"detected_document_type": kind, "detected_document_title": cover[:500], "full_report": True,
            "document_title_evidence": title_evidence, **financial_evidence, "cover_page": cover_index + 1,
            "submission_letter_pages": list(range(1, cover_index + 1)),
            "official_annual_label_required": bool(contextual_annual),
            "classification_method": "cover identity and in-document audited financial statements, notes and governance"}

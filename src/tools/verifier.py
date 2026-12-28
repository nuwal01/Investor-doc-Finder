"""Conservative content-based annual-report verification; URL dates are ignored."""
import hashlib
import re
import unicodedata
import io
import zipfile
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from urllib.parse import urldefrag

import pymupdf
from langdetect import DetectorFactory, detect_langs
from langdetect.lang_detect_exception import LangDetectException

from src.tools.errors import NonPdfDocument, ProviderError, StaleDocument, VerificationError
from src.tools.filings import filing_authority
from src.tools.fetcher import SafeFetcher
from src.tools.inspector import OfficialInspector, identity_match, on_official_domain
from src.tools.document_identity import ANNUAL_TITLE, VERIFICATION_VERSION, document_identity
from src.tools.ocr import recover_pdf_text
from src.tools.financial_content import financial_priority, financial_sections
from src.tools.report_evidence import navigation_evidence
from src.tools.jurisdiction import extract_issuer_jurisdiction
from src.tools.diagnostics import timed, record

DetectorFactory.seed = 0


@dataclass(frozen=True)
class VerifiedPDF:
    url: str
    period: str
    period_end_year: int
    language: str
    evidence: dict[str, Any]
    sha256: str
    content: bytes


def _reporting_period(text: str, verified_annual_identity: bool = False) -> dict[str, Any]:
    # Only explicit annual-report captions or fiscal year-ended statements qualify.
    # Financial comparisons and upload/creation metadata are deliberately excluded.
    normalized = re.sub(r"\s+", " ", text.replace("\u2013", "-").replace("\u2014", "-"))
    front = normalized[:50_000]
    arabic_caption = re.search(r"التقرير\s+السنوي\s+(?:لعام\s+)?((?:19|20)\d{2})", front[:6000])
    arabic_months = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
    if arabic_caption:
        for match in re.finditer(r"(?:للسنة\s+المنتهية|كما)\s+في\s+(\d{1,2})\s+(" + '|'.join(arabic_months) + r")\s+((?:19|20)\d{2})", normalized):
            day, month, year = match.groups()
            if year != arabic_caption.group(1):
                continue
            ended = date(int(year), arabic_months.index(month) + 1, int(day))
            start = ended.year - 1 if (ended.month, ended.day) != (12, 31) else None
            return {'period': f'FY {start}–{ended.year}' if start else year, 'period_end_year': ended.year,
                    'period_start_year': start, 'reporting_period_end_date': ended.isoformat(),
                    'period_evidence': match.group(), 'reporting_period_description': f'Year ended {ended.isoformat()}'}
    annual = list(re.finditer(ANNUAL_TITLE, front, re.I))
    if not annual and not verified_annual_identity:
        raise VerificationError("PDF content does not identify an annual report.")
    # Explicit local-calendar captions, not upload dates or a guessed December end.
    japanese = re.search(r"至\s*((?:19|20)\d{2})年\s*(\d{1,2})月\s*(\d{1,2})日", front[:6000])
    turkish = re.search(r"1\s+Ocak\s*-\s*31\s+Aral[ıi]k\s+((?:19|20)\d{2})", normalized, re.I)
    if japanese or turkish:
        if japanese:
            ended = date(*map(int, japanese.groups()))
            evidence = japanese.group()
        else:
            ended = date(int(turkish.group(1)), 12, 31)
            evidence = turkish.group()
        start = ended.year - 1 if (ended.month, ended.day) != (12, 31) else None
        return {"period": f"FY {start}–{ended.year}" if start else str(ended.year),
                "period_end_year": ended.year, "period_start_year": start,
                "reporting_period_end_date": ended.isoformat(), "period_evidence": evidence,
                "reporting_period_description": f"Year ended {ended.isoformat()}"}
    range_pattern = re.compile(r"\b(20\d{2}|19\d{2})\s*[-/]\s*(20\d{2}|19\d{2}|\d{2})\b")
    caption_period = None
    generic_caption = re.search(r"\breport\s+(?:for\s+)?(?:fiscal\s+)?((?:19|20)\d{2})\b", front[:1000], re.I)
    if (verified_annual_identity and generic_caption
            and (not annual or generic_caption.start() < annual[0].start())):
        year = int(generic_caption.group(1))
        caption_period = (str(year), year, None, generic_caption.group(0))
    for caption in annual[:15]:
        if caption_period:
            break
        window = front[max(0, caption.start() - 80):caption.end() + 160]
        ranges = list(range_pattern.finditer(window))
        if ranges:
            match = min(ranges, key=lambda item: abs(item.start() - min(80, caption.start())))
            start = int(match.group(1))
            end = int(match.group(2)) if len(match.group(2)) == 4 else start // 100 * 100 + int(match.group(2))
            if end == start + 1:
                caption_period = (f"FY {start}\u2013{end}", end, start, window.strip())
                break
            raise VerificationError("The caption identifies an unsupported or ambiguous multi-year reporting period.")
        after = front[caption.end():caption.end() + 65]
        match = re.match(r"[\s:|,-]*(?:for\s+(?:the\s+)?(?:year\s+)?)?(20\d{2}|19\d{2})\b", after, re.I)
        if match:
            year = int(match.group(1))
            caption_period = (str(year), year, None, front[caption.start():caption.end() + match.end()].strip())
            break
        before = front[max(0, caption.start() - 12):caption.start()]
        match = re.search(r"\b(20\d{2}|19\d{2})\s*$", before)
        if match:
            year = int(match.group(1))
            caption_period = (str(year), year, None, before + caption.group(0))
            break

    # A cover's single year is a label, not evidence of a December year end.
    # Read actual annual-period captions throughout the sampled financial pages;
    # retain only dates matching that label so comparative statements cannot win.
    months = ("january", "february", "march", "april", "may", "june", "july", "august",
              "september", "october", "november", "december")
    month_pattern = "(?:" + "|".join(months) + ")"
    year_pattern = r"(?:19|20)\d{2}"
    date_pattern = (rf"(?:\d{{1,2}}(?:st|nd|rd|th)?\s+{month_pattern}\s*,?\s*{year_pattern}"
                    rf"|{month_pattern}\s+\d{{1,2}}(?:st|nd|rd|th)?\s*,?\s*{year_pattern})")
    ended_pattern = re.compile(
        rf"(?P<caption>(?:(?:financial|fiscal)\s+)?years?|(?:52|53|fifty[- ]two|fifty[- ]three)[- ]weeks?(?:\s+(?:period|year))?)"
        rf"\s+(?:ended|ending)\s+(?:on\s+)?(?P<date>{date_pattern})", re.I,
    )
    ended_dates = []
    for match in ended_pattern.finditer(normalized):
        words = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", match.group("date").lower())
        numbers = re.findall(r"\d+", words)
        month = next((index for index, name in enumerate(months, 1) if name in words), None)
        try:
            ended = date(int(numbers[-1]), month, int(numbers[0]))
        except (ValueError, TypeError, IndexError):
            continue
        if caption_period and ended.year != caption_period[1]:
            if (annual and caption_period[2] is None and match.start() < annual[0].end() + 200
                    and re.match(r"(?:financial|fiscal)\s+year", match.group("caption"), re.I)):
                raise VerificationError("The report's cover year and explicit fiscal year-end date disagree; the reporting period needs clarification.")
            continue
        ended_dates.append((match, ended))
    if ended_dates:
        match, ended = ended_dates[0]
        # Explicit fiscal ranges remain the issuer's stated range. Otherwise a
        # December 31 year end is a calendar year, including US fiscal wording.
        start_year = caption_period[2] if caption_period else None
        if start_year is None and (ended.month, ended.day) != (12, 31):
            start_year = ended.year - 1
        period = f"FY {start_year}\u2013{ended.year}" if start_year is not None else str(ended.year)
        result = {"period": period, "period_end_year": ended.year, "period_start_year": start_year,
                  "period_evidence": match.group(0), "reporting_period_end_date": ended.isoformat(),
                  "reporting_period_description": f"Year ended {ended.day} {months[ended.month - 1].title()} {ended.year}"}
        duration = re.search(r"\b(52|53|fifty[- ]two|fifty[- ]three)\b", match.group("caption"), re.I)
        if duration:
            weeks = 53 if duration.group(0).lower() in {"53", "fifty-three", "fifty three"} else 52
            result["reporting_period_weeks"] = weeks
            result["reporting_period_start_date"] = (ended - timedelta(weeks=weeks) + timedelta(days=1)).isoformat()
            result["reporting_period_description"] = f"{weeks} weeks ended {ended.day} {months[ended.month - 1].title()} {ended.year}"
        return result
    if caption_period:
        period, end, start, evidence = caption_period
        return {"period": period, "period_end_year": end, "period_start_year": start, "period_evidence": evidence}
    raise VerificationError("The annual report's reporting period could not be established from its content.")


def _period_from_text(text: str) -> tuple[str, int, int | None, str]:
    period = _reporting_period(text)
    return period["period"], period["period_end_year"], period["period_start_year"], period["period_evidence"]


class PdfVerifier:
    def __init__(self, fetcher):
        self.fetcher = fetcher if hasattr(fetcher, "fetch") else SafeFetcher(fetcher)

    async def close(self):
        await self.fetcher.close()

    @timed('pdf_verification')
    async def verify(self, url: str, company, request, source_page: str | None = None,
                     source_links: list[str] | None = None) -> VerifiedPDF:
        provenance: dict[str, Any] = {}
        link_context = None
        if source_page:
            # Re-read the source. A caller-provided list alone is never proof of a link.
            page = await OfficialInspector(self.fetcher).inspect(source_page, company)
            normalized_url = urldefrag(url)[0]
            if not page.official or normalized_url not in page.pdf_links:
                raise VerificationError("The official company page does not link to this PDF.")
            provenance = {"kind": "official_page_link", "source_page": page.url, "linked_url": normalized_url,
                          "page_title": page.title, "company_identity": identity_match(page.text, company)}
            link_context = page.link_contexts.get(normalized_url)
            provenance["link_context"] = link_context
        elif filing_authority(url):
            provenance = filing_authority(url)
        elif not on_official_domain(url, company.official_domains):
            raise VerificationError("The PDF needs a link from a verified official company page.")
        if filing_authority(url):
            # An issuer page can link a filing; it remains exchange/regulator filed.
            provenance.update(filing_authority(url))
        document = await self.fetcher.fetch(url)
        fetch_response = {"status": 200, "url": document.url, "mime_type": document.content_type,
                          "bytes": len(document.content), "pdf_signature": document.content.startswith(b"%PDF-"),
                          "redirect_chain": list(document.redirect_chain)}
        if provenance.get("kind") in {"exchange_filed", "regulator_filed"}:
            if any(not filing_authority(hop) or filing_authority(hop)["authority"] != provenance["authority"]
                   for hop in [*document.redirect_chain, document.url]):
                raise VerificationError("The filing redirected outside its recognized authority routes.")
        if not provenance and not on_official_domain(document.url, company.official_domains):
            raise VerificationError("The PDF redirected away from the official domain without page provenance.")
        if not provenance:
            provenance = {"kind": "official_domain", "domain_url": document.url}
        provenance["publisher_relation"] = (
            provenance["kind"] if provenance["kind"] in {"exchange_filed", "regulator_filed"}
            else "company_published" if on_official_domain(document.url, company.official_domains)
            else "officially_linked_host"
        )
        if not document.content.startswith(b"%PDF-"):
            if document.content_type in {"text/html", "application/xhtml+xml"}:
                error = StaleDocument(document.url)
                error.fetch_response = fetch_response
                raise error
            if document.content.startswith(b"PK"):
                try:
                    with zipfile.ZipFile(io.BytesIO(document.content)) as archive:
                        if 'word/document.xml' in archive.namelist():
                            raise NonPdfDocument('Word (DOCX)')
                except zipfile.BadZipFile:
                    pass
            if document.content.startswith(b'{\\rtf'):
                raise NonPdfDocument('RTF')
            if document.content_type not in {"application/pdf", "application/octet-stream", "binary/octet-stream"}:
                raise VerificationError("The source did not return PDF bytes or a PDF MIME type.")
            raise VerificationError("The download does not have a PDF signature.")
        content_started = time.perf_counter()
        try:
            from src.runtime.parser import verify_content
            content_evidence = await verify_content(self.fetcher, document.content, company, request, link_context)
        except VerificationError as exc:
            exc.fetch_response = fetch_response
            raise
        finally:
            record('pdf_content', content_started)
        evidence = {**content_evidence, "official_provenance": provenance,
                    "fetch_response": fetch_response,
                    "mime_type": document.content_type, "pdf_signature": True,
                    "pdf_identity_method": "PDF signature and parsed full-document contents; MIME recorded separately",
                    "redirect_chain": list(document.redirect_chain), "verification_version": VERIFICATION_VERSION}
        return VerifiedPDF(document.url, evidence["period"], evidence["period_end_year"], evidence["language"],
                           evidence, hashlib.sha256(document.content).hexdigest(), document.content)

    def _verify_content(self, content: bytes, company, request, link_context=None) -> dict[str, Any]:
        parsing_started = time.perf_counter()
        try:
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                if pdf.needs_pass or pdf.page_count < 1 or pdf.page_count > self.fetcher.settings.max_pdf_pages:
                    raise VerificationError("The PDF is encrypted, empty, or exceeds the page limit.")
                pages: list[str] = []
                limit = self.fetcher.settings.max_pdf_text_chars
                def extract_page(page):
                    def reading_order(clip=None):
                        # Sort blocks geometrically without interleaving sentences
                        # from independent columns on audit/notes pages.
                        return '\n'.join(block[4] for block in page.get_text('blocks', clip=clip, sort=True) if block[6] == 0)
                    # Two-page spreads are still one physical PDF page. Inspect each
                    # half's headings without losing the physical page evidence number.
                    if page.rect.width > page.rect.height * 1.25:
                        rect = page.rect
                        middle = (rect.x0 + rect.x1) / 2
                        clips = [pymupdf.Rect(rect.x0, rect.y0, middle, rect.y1),
                                 pymupdf.Rect(middle, rect.y0, rect.x1, rect.y1)]
                        text = "\f".join(reading_order(clip) for clip in clips)
                    else:
                        text = reading_order()
                    # PDF drawing order need not be reading order. Preserve lines and
                    # spread boundaries, without layout padding consuming the text budget.
                    return re.sub(r"[^\S\n\f]+", " ", text)
                raw_pages = []
                raw_characters = 0
                for page in pdf:
                    page_text = unicodedata.normalize('NFKC', extract_page(page))[:30000]
                    raw_characters += len(page_text)
                    if raw_characters > getattr(self.fetcher.settings, 'max_pdf_raw_text_chars', 8_000_000):
                        raise ProviderError('source_unavailable', 'PDF extraction reached its resource limit.')
                    raw_pages.append(page_text)
                limit -= max(0, len(raw_pages) - 1)  # Include page separators in the text budget.
                ocr_evidence = {"method": "not_needed", "pages": []}
                native_recovery_needed = False
                if request.language == 'ar' and (re.search(ANNUAL_TITLE, raw_pages[0], re.I) or len(raw_pages[0].strip()) < 30):
                    try:
                        # Check extraction quality first. Issuer/period verification
                        # still runs below on the final evidence, with no bypass.
                        document_identity(raw_pages, link_context, preference=request.financial_scope)
                    except VerificationError:
                        native_recovery_needed = True
                if native_recovery_needed:
                    from src.tools.native_extraction import recover_arabic_regions
                    recovered, ocr_evidence = recover_arabic_regions(pdf)
                    for index in {key[0] for key in recovered}:
                        parts = raw_pages[index].split('\f')
                        for half in range(len(parts)):
                            if (index, half) in recovered:
                                parts[half] = unicodedata.normalize('NFKC', recovered[index, half])
                        raw_pages[index] = '\f'.join(parts)[:30000]
                if request.language == "en" and (re.search(ANNUAL_TITLE, raw_pages[0], re.I)
                        or (len(raw_pages[0].strip()) < 30 and pdf[0].get_images())):
                    ocr_config = {option: getattr(self.fetcher.settings, setting, '') for option, setting in
                                  [('executable', 'tesseract_executable'), ('data_dir', 'tesseract_data_dir')]
                                  if getattr(self.fetcher.settings, setting, '')}
                    recovered, ocr_evidence = recover_pdf_text(pdf, raw_pages, **ocr_config)
                    for index, recovered_text in recovered.items():
                        raw_pages[index] = unicodedata.normalize("NFKC", recovered_text)[:30000]
                # Keep an overview of every page, then spend the remaining budget on cover and
                # actual financial-section pages. Long URDs put the audit far beyond page 80.
                base = min(500, limit // max(1, len(raw_pages)))
                pages = [text[:base] for text in raw_pages]
                remaining = limit - sum(map(len, pages))
                financial = r"ba[lti]ance\s+sheet|(?:cash\s*flow|income)\s+statement|statement.{0,40}(?:income|profit|cash|equity)"
                def priority(index):
                    text = re.sub(r"\s+", " ", raw_pages[index])
                    if index < 3:
                        return 0, index
                    section_priority = min(financial_priority(region) for region in raw_pages[index].split("\f"))
                    if section_priority < 4:
                        return section_priority, index
                    if re.search(r"\bopinion\b|denetci|denetçi|監査意見|المراجع", text, re.I) and re.search(r"audit|denet|監査|المراجع", text, re.I):
                        return 1, index
                    if any(re.search(financial, re.sub(r"\s+", " ", region)[:900], re.I)
                           for region in raw_pages[index].split("\f")):
                        return 2, index
                    if re.search(r"notes\s+to.{0,50}financial", text[:900], re.I):
                        return 3, index
                    return 4, index
                order = sorted(range(len(pages)), key=priority)
                for index in order:
                    extra = min(remaining, max(0, min(12000, len(raw_pages[index])) - len(pages[index])))
                    pages[index] = raw_pages[index][:len(pages[index]) + extra]
                    remaining -= extra
                    if remaining <= 0:
                        break
                page_count = pdf.page_count
                page_labels = [page.get_label() for page in pdf]
        except (VerificationError, ProviderError):
            raise
        except MemoryError:
            raise ProviderError('source_unavailable', 'PDF extraction reached its memory limit.') from None
        except Exception as exc:
            if type(exc).__name__ == 'FzErrorMemory':
                raise ProviderError('source_unavailable', 'PDF extraction reached its memory limit.') from None
            raise VerificationError("The downloaded bytes could not be parsed as a PDF.") from exc
        finally:
            record('pdf_parse_extract', parsing_started)
        text = "\n".join(pages)
        front = text[:12_000]
        # A literal legal-name/brand definition in the same artifact can bridge
        # the brand on its cover to the formal issuer named by its auditor.
        issuer_alias_evidence = []
        company = company.model_copy(deep=True)
        for number, page in enumerate(raw_pages[:12], 1):
            for match in re.finditer(r'(شركة\s+[\u0621-\u064a\s]{5,100})\s*\(\s*([^)]{2,100})\)', page):
                if identity_match(match.group(2), company):
                    alias = re.sub(r'\s+', ' ', match.group(1)).strip()
                    if alias not in company.aliases:
                        company.aliases.append(alias)
                        issuer_alias_evidence.append({'page': number, 'legal_name': alias, 'definition': match.group()})
        identity = identity_match(front, company)
        recovery_incomplete = bool(ocr_evidence.get('unresolved_pages') or (
            ocr_evidence.get('method') == 'unavailable'
            and (ocr_evidence.get('required_pages') or ocr_evidence.get('attempted_pages'))))
        def recovery_unavailable():
            return ProviderError('source_unavailable',
                'Local text recovery is unavailable; financial completeness could not be assessed.')
        if not identity:
            if recovery_incomplete and any(page <= 12 for page in
                    ocr_evidence.get('required_pages', ocr_evidence.get('attempted_pages', []))):
                raise recovery_unavailable()
            raise VerificationError("The PDF's opening pages do not identify the requested company.")
        try:
            classification = document_identity(pages, link_context,
                                               company=company, preference=request.financial_scope)
        except VerificationError as exc:
            if exc.reason_code == 'financial_sections_missing' and recovery_incomplete:
                raise recovery_unavailable() from None
            raise
        period_details = _reporting_period(text, verified_annual_identity=classification["full_report"])
        end, start = period_details["period_end_year"], period_details["period_start_year"]
        if request.period_end_year is not None and end != request.period_end_year:
            raise VerificationError("The PDF's reporting period does not match the requested year.")
        if request.period_start_year is not None and start != request.period_start_year:
            raise VerificationError("The PDF does not establish the requested fiscal year range.")
        financial_started = time.perf_counter()
        try:
            classification.update(financial_sections(pages, end, company, request.financial_scope))
        except VerificationError as exc:
            if exc.reason_code == 'financial_sections_missing' and recovery_incomplete:
                raise recovery_unavailable() from None
            raise
        finally:
            record('financial_audit_verification', financial_started)
        classification.update(navigation_evidence(classification, page_count, page_labels))
        jurisdiction = extract_issuer_jurisdiction(raw_pages, company)
        if request.country and jurisdiction.get('country') != request.country:
            raise VerificationError("The PDF does not establish the requested issuer country of incorporation or domicile.")
        language_sample = re.sub(r"\b\S*(?:https?://|www\.)\S*", " ", text[:35_000])
        if sum(character.isalpha() for character in language_sample) < 250:
            raise VerificationError("The PDF has too little extractable text to verify its language.")
        try:
            languages = detect_langs(language_sample)
        except LangDetectException as exc:
            raise VerificationError("The PDF's language could not be established.") from exc
        detected = languages[0]
        if detected.lang != request.language or detected.prob < 0.90:
            raise VerificationError("The PDF's content language does not match the requested language.")
        return {**classification, "company_name": identity, "company_evidence": front[:1000], "report_type": "annual_report",
                "requested_document_type": request.report_type,
                **period_details, "language": detected.lang,
                "language_confidence": round(detected.prob, 4), "language_method": "langdetect-1.0.9",
                "pdf_parser": "PyMuPDF", "page_count": page_count, "extracted_characters": len(text), "ocr": ocr_evidence,
                "issuer_alias_evidence": issuer_alias_evidence, "issuer_jurisdiction": jurisdiction}


PDFVerifier = PdfVerifier

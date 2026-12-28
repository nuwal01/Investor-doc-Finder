"""Conservative interpretation of clear single-company annual report requests."""
import re
import unicodedata
from dataclasses import dataclass, field

from src.agent.state import Clarification, ReportRequest

LANGUAGES = {
    "english": "en", "hindi": "hi", "french": "fr", "german": "de",
    "spanish": "es", "japanese": "ja", "chinese": "zh", "tamil": "ta",
    "turkish": "tr", "arabic": "ar", "türkçe": "tr", "العربية": "ar", "日本語": "ja",
}


@dataclass
class Interpretation:
    request: ReportRequest | None = None
    clarification: Clarification | None = None
    needs_model: bool = False
    # Even when the issuer needs model help, deterministic constraints take priority.
    explicit: dict = field(default_factory=dict)


def normalize_company(text: str) -> str:
    text = fold_text(text)
    text = re.sub(r"^the\s+", "", text)
    text = re.sub(r"\b(limited|ltd|incorporated|inc|corporation|corp|plc|company)\b", "", text.casefold())
    return "".join(c for c in text if c.isalnum())


def discovery_name(text: str) -> str:
    """A query variation only; identity must still match the original requested entity."""
    name = re.sub(r"(?:[,. ]+\b(?:limited|ltd|incorporated|inc|corporation|corp|plc)\b\.?)+\s*$", "", text, flags=re.I)
    return name.strip() or text


def fold_text(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


def parse_request(query: str) -> Interpretation:
    text = query.strip()
    if not text:
        return Interpretation(clarification=Clarification(question="Which company and reporting year do you need?"))
    if re.search(r"\b(quarterly|quarter|earnings|sustainability|interim|half[- ]year|q[1-4]|"
                 r"(?:esg|csr|brsr)\s+reports?)\b", text, re.I):
        return Interpretation(clarification=Clarification(question="I find annual reports. Which company and annual reporting year do you need?"))
    if re.search(r"\b(versus|vs)\b|;", text, re.I):
        return Interpretation(clarification=Clarification(question="Please choose one company and one reporting period for this search."))

    language = "en"
    explicit_language = False
    scope = "prefer_consolidated"
    scopes = {"consolidated" if word.lower() == "consolidated" else "standalone"
              for word in re.findall(r"\b(consolidated|standalone|separate)\b", text, re.I)}
    if len(scopes) > 1:
        return Interpretation(clarification=Clarification(question="Do you need consolidated or standalone financial statements?"))
    if scopes:
        scope = next(iter(scopes))
        text = re.sub(r"\b(consolidated|standalone|separate)\b", " ", text, flags=re.I)
    for word, code in LANGUAGES.items():
        if re.search(rf"\b{word}\b", text, re.I):
            if explicit_language and language != code:
                return Interpretation(clarification=Clarification(question="Which single report language should I use?"))
            language = code
            explicit_language = True
            text = re.sub(rf"\b(?:in\s+)?{word}\b", " ", text, flags=re.I)
    native_language = None
    for term, code in [("faaliyet raporu", "tr"), ("التقرير السنوي", "ar"), ("有価証券報告書", "ja")]:
        if term in text.casefold():
            if not explicit_language:
                if native_language and native_language != code:
                    return Interpretation(clarification=Clarification(question="Which single report language should I use?"))
                language = native_language = code
            text = re.sub(re.escape(term), " ", text, flags=re.I)
    latest = bool(re.search(r"\b(latest|newest|most recent)\b", text, re.I))
    text = re.sub(r"\bfy(?=(?:19|20)\d{2}\b)", "FY ", text, flags=re.I)
    start, end = None, None
    year_range = re.search(r"\b(20\d{2}|19\d{2})\s*[-–—/]\s*(20\d{2}|19\d{2}|\d{2})\b", text)
    if year_range:
        start = int(year_range.group(1))
        raw_end = year_range.group(2)
        end = int(raw_end) if len(raw_end) == 4 else (start // 100) * 100 + int(raw_end)
        if end != start + 1:
            return Interpretation(clarification=Clarification(question="Please specify a single reporting year or consecutive fiscal year, such as FY 2021–2022."))
        text = text[:year_range.start()] + " " + text[year_range.end():]
        if re.search(r"\b(?:20|19)\d{2}\b", text):
            return Interpretation(clarification=Clarification(question="Which single reporting year should I look for?"))
    else:
        years = re.findall(r"\b(?:20|19)\d{2}\b", text)
        if len(years) > 1:
            return Interpretation(clarification=Clarification(question="Which single reporting year should I look for?"))
        if years:
            end = int(years[0])
            text = re.sub(r"\b(?:20|19)\d{2}\b", " ", text)
    if latest and end is not None:
        return Interpretation(clarification=Clarification(question="Do you want the latest report or the specific reporting year?"))

    text = re.sub(r"^\s*(?:(?:please|can you|could you)\s+)*(?:find me|find|show me|show|get me|get|give me|i need|i want|download|fetch)\s+(?:the\s+)?", " ", text, flags=re.I)
    text = re.sub(r"\b(?:(?:the|an?)\s+)?(?:annual\s+financial\s+statements|"
                  r"(?:(?:integrated\s+)?annual\s+(?:(?:financial|integrated)\s+)?)?reports?"
                  r"(?:\s+(?:and|&)\s+accounts)?)\b", " ", text, flags=re.I)
    text = re.sub(r"\b(?:can you|could you|please|find me|find|show me|show|get me|get|give me|i need|i want|download|fetch|for|from|in|financial year|fiscal year|fy|latest|newest|most recent|pdf)\b", " ", text, flags=re.I)
    text = re.sub(r"['’]s\b", "", text)
    company = re.sub(r"\s+", " ", text).strip(" .?!:;,\t\n\"'")
    company = re.sub(r"^of\s+", "", company, flags=re.I)
    if not 2 <= len(company) <= 160 or not normalize_company(company):
        return Interpretation(clarification=Clarification(question="Which company do you mean?"))
    if end is None and not latest:
        return Interpretation(
            request=ReportRequest(company_query=company, language=language, financial_scope=scope),
            clarification=Clarification(
                question=f"Which reporting year do you need for {company}?",
                choices=[f"{query.strip()} latest"],
            ),
        )
    conjunction_parts = re.split(r"\s+and\s+", company, flags=re.I)
    ambiguous_conjunction = len(conjunction_parts) > 1 and len({normalize_company(p) for p in conjunction_parts}) > 1
    if ambiguous_conjunction or len(company.split()) > 7 or re.search(r"\b(that|makes|called|about|around|last|previous|year)\b", company, re.I):
        explicit = {"period_start_year": start, "period_end_year": end, "latest": latest}
        if explicit_language or native_language:
            explicit["language"] = language
        if scopes:
            explicit["financial_scope"] = scope
        return Interpretation(needs_model=True, explicit=explicit)
    return Interpretation(request=ReportRequest(
        company_query=company, period_start_year=start, period_end_year=end, language=language, latest=latest,
        financial_scope=scope,
    ))

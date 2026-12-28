"""Inspect actual HTML, keeping source data separate from agent instructions."""
import re
import json
import copy
from contextvars import ContextVar
from difflib import SequenceMatcher
from dataclasses import dataclass, field, asdict
from urllib.parse import urldefrag, urljoin, urlsplit

from bs4 import BeautifulSoup

from src.tools.errors import VerificationError
from src.agent.parsing import fold_text, normalize_company
from src.tools.diagnostics import timed
from src.tools.diagnostics import record
import time

_inspections = ContextVar('idf_inspections', default=None)


def begin_inspections():
    return _inspections.set({})


def end_inspections(token):
    _inspections.reset(token)


def on_official_domain(url: str, domains: list[str]) -> bool:
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return any(host == domain.lower().strip(".") or host.endswith("." + domain.lower().strip("."))
               for domain in domains if domain and "/" not in domain)


def normalized_words(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", fold_text(value), re.UNICODE))


def identity_match(text: str, company) -> str | None:
    normalized = " " + normalized_words(text) + " "
    for name in [company.name, *company.aliases]:
        value = normalized_words(name)
        if len(value.replace(" ", "")) >= 4 and f" {value} " in normalized:
            return name
        # Legal suffixes and typographical spacing do not change identity.
        core = normalize_company(name)
        for size in range(1, len(value.split()) + 2):
            words = normalized.split()
            if len(core) >= 4 and any(normalize_company(" ".join(words[i:i + size])) == core
                                      for i in range(len(words) - size + 1)):
                return name
    return None


def legal_name_variant(text: str, requested: str) -> str | None:
    """Propose a narrowly misspelled legal name from the source, never from similarity alone."""
    query = normalized_words(requested).split()
    suffixes = {"limited", "ltd", "plc", "inc", "corporation", "corp"}
    query = [w for w in query if w not in suffixes]
    if len(query) < 2 or len("".join(query)) < 10:
        return None
    words = re.findall(r"[\w]+", text, re.UNICODE)
    matches = {}
    for end, word in enumerate(words):
        if word.casefold() not in suffixes or end < len(query):
            continue
        candidate = " ".join(words[end - len(query):end + 1])
        parts = normalized_words(candidate).split()[:-1]
        # Preserve the distinctive final company word; allow one small spelling variation.
        if parts[-1] != query[-1] or sum(a != b for a, b in zip(parts, query)) != 1:
            continue
        if SequenceMatcher(None, "".join(query), "".join(parts)).ratio() >= 0.94:
            matches[normalize_company(candidate)] = candidate
    return next(iter(matches.values())) if len(matches) == 1 else None


@dataclass(frozen=True)
class PageResult:
    url: str
    title: str
    text: str
    pdf_links: list[str]
    official: bool
    page_links: list[str] = field(default_factory=list)
    link_contexts: dict[str, dict] = field(default_factory=dict)
    resource_failures: list[dict] = field(default_factory=list)
    resolved_company_name: str | None = None
    publisher_evidence: dict = field(default_factory=dict)


class OfficialInspector:
    def __init__(self, fetcher):
        self.fetcher = fetcher

    @timed('official_page')
    async def inspect(self, url: str, company) -> PageResult:
        cache = _inspections.get()
        key = (id(self.fetcher), url, json.dumps(company.model_dump(mode='json'), sort_keys=True))
        if cache is not None and key in cache:
            record('page_inspection_reuse', time.perf_counter())
            return copy.deepcopy(cache[key][1])
        document = await self.fetcher.fetch(url, max_bytes=self.fetcher.settings.max_page_bytes)
        if document.content_type not in {"text/html", "application/xhtml+xml"}:
            raise VerificationError("The investor page did not return HTML.")
        soup = BeautifulSoup(document.content, "html.parser")
        from src.tools.publisher_identity import publisher_identity
        publisher = publisher_identity(soup, document.url, company) if not company.official_domains else None
        failures = []
        if (soup.select('script[type="module"]') and not soup.select('a[href*=".pdf"]')
                and re.search(r"financial|annual|report", urlsplit(document.url).path, re.I)
                and on_official_domain(document.url, company.official_domains)):
            from src.tools.renderer import render_page
            try:
                rendered, failures = await render_page(document.url, self.fetcher)
                soup = BeautifulSoup(rendered, "html.parser")
            except Exception:
                failures = [{"url": document.url, "reason": "Dynamic listing unavailable within rendering budget"}]
        title = soup.title.get_text(" ", strip=True)[:500] if soup.title else ""
        for element in soup(["script", "style", "template", "noscript"]):
            element.decompose()
        text = soup.get_text(" ", strip=True)[:100_000]
        identity = identity_match(title + " " + text, company)
        resolved_name = None
        if not identity:
            resolved_name = legal_name_variant(text, company.name)
            identity = resolved_name
        if not identity:
            # A legal-name qualifier can be absent from the investor page's brand title.
            # This establishes page provenance only; the PDF must still identify the requested entity.
            brand = next(iter(re.sub(r"^the\s+", "", normalized_words(company.name)).split()), "")
            host_parts = (urlsplit(document.url).hostname or "").split(".")
            if len(brand) >= 4 and brand in host_parts and brand in normalized_words(title).split():
                identity = brand
        official = bool((on_official_domain(document.url, company.official_domains) and identity) or publisher)
        page_domains = company.official_domains or ([urlsplit(document.url).hostname] if publisher else [])
        pdf_links: list[str] = []
        page_links: list[str] = []
        contexts: dict[str, dict] = {}
        for anchor in soup.find_all("a", href=True):
            href = str(anchor["href"]).strip()
            if re.match(r'^www\.[a-z0-9.-]+(?:/|$)', href, re.I):
                href = 'https://' + href
            target = urldefrag(urljoin(document.url, href))[0]
            try:
                parts = urlsplit(target)
            except ValueError:
                continue
            if parts.scheme not in {"http", "https"} or len(target) > 2048:
                continue
            label = anchor.get_text(" ", strip=True).lower()
            row = anchor.find_parent("tr")
            container = row or anchor.find_parent(["li", "article"]) or anchor.parent
            heading = anchor.find_previous(["h1", "h2", "h3", "h4", "h5", "h6"])
            context = {"anchor_text": anchor.get_text(" ", strip=True),
                       "heading": heading.get_text(" ", strip=True)[:300] if heading else "",
                       "row_text": container.get_text(" ", strip=True)[:1500], "source_page": document.url}
            context["years"] = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", context["row_text"])
            contexts[target] = context
            document_context = ' '.join((context['row_text'], context['heading'], parts.path.rsplit('/', 1)[-1]))
            html_navigation = (parts.path.lower().endswith(('.html', '.htm'))
                               or bool(re.search(r'download[-_]?cent(?:er|re)', parts.path, re.I)))
            if parts.path.lower().endswith((".pdf", ".docx", ".doc")) or (not html_navigation and (
                ("download" in parts.path.lower() and re.search(r"annual|registration|report|document", label))
                or "pdf" in anchor.get("type", "")
                or (re.search(r"\bdownload\b", label, re.I)
                    and re.search(r"annual|registration|10.?k", document_context, re.I))
            )):
                if target not in pdf_links:
                    pdf_links.append(target)
            elif on_official_domain(target, page_domains) and re.search(
                r"investor|annual|financial|reports|shareholder|results|publication|(?:^|/)ir/|投資家|有価証券|المستثمر|التقارير", urlsplit(href).path + " " + label, re.I
            ):
                if target not in page_links and target != document.url:
                    page_links.append(target)
        # The controller ranks these before taking its bounded navigation slice.
        # Truncating DOM order here can hide the relevant archive below menus.
        result = PageResult(document.url, title, text, pdf_links, official, page_links, contexts, failures, resolved_name, publisher or {})
        if cache is not None and official and len(cache) < 8:
            size = len(json.dumps(asdict(result), ensure_ascii=False).encode('utf-8'))
            if sum(item[0] for item in cache.values()) + size <= 8 * 1024 * 1024:
                cache[key] = (size, copy.deepcopy(result))
        return result


PageInspector = OfficialInspector

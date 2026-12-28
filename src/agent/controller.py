"""Bounded execution loop: tools produce evidence; models never certify reports."""
import asyncio
import hashlib
import inspect
import re
import unicodedata
import time
import math
import json
from difflib import SequenceMatcher
from collections import deque
from datetime import datetime, timezone
from urllib.parse import unquote, urlsplit
from uuid import NAMESPACE_URL, uuid5

from pydantic import ValidationError
import tldextract

from src.agent.parsing import LANGUAGES, discovery_name, normalize_company, parse_request
from src.agent.state import Action, Clarification, Company, Report, ReportRequest, Task, TaskStatus, utcnow
from src.memory.catalogue import CatalogueError
from src.tools.document_identity import current_verification
from src.tools.errors import ProviderError, VerificationError
from src.tools.filings import filing_authority
from src.tools.inspector import identity_match, begin_inspections, end_inspections
from src.agent.constraints import merge_constraints, report_matches_constraints
from src.tools import diagnostics
from src.tools.fetcher import begin_page_reads, end_page_reads


class BudgetExceeded(Exception):
    pass


# Bundled suffix data avoids a hidden provider call and disk/network access during parsing.
DOMAIN_PARTS = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)


class Agent:
    def __init__(self, settings, catalog, search, inspector, verifier, groq=None, embedder=None):
        self.settings = settings
        self.catalog = catalog
        self.search = search
        self.inspector = inspector
        self.verifier = verifier
        self.groq = groq
        self.embedder = embedder
        self._locks: dict[str, asyncio.Lock] = {}
        self._lock_users: dict[str, int] = {}
        # Public discovery outcomes only; never store user history, auth or PDFs.
        self._recent_outcomes: dict[str, tuple[float, dict]] = {}

    async def run(self, query: str, task: Task | None = None) -> Task:
        task = task or Task(query=query)
        task.query = query
        task.status = TaskStatus.RUNNING
        started = time.perf_counter()
        trace_token = diagnostics.bind(task.diagnostics, task._started, task.stage_summary)
        page_token = begin_page_reads()
        inspection_token = begin_inspections()
        try:
            async with asyncio.timeout(self.settings.max_elapsed_seconds) as deadline:
                return await self._run(task)
        except (TimeoutError, BudgetExceeded):
            diagnostics.record('task_deadline' if deadline.expired() else 'task_budget', started)
            result = self._finish_unverified(task, TaskStatus.LIMIT_REACHED, "The search reached its execution limit. Try a more specific company and reporting year.")
            self._remember_unresolved(result)
            return result
        except CatalogueError:
            return task.finish(TaskStatus.SOURCE_UNAVAILABLE,
                "The report catalogue could not confirm or save this result. Please try again later.")
        except Exception as exc:
            # Provider errors carry safe, enumerated codes. Never expose arbitrary exception strings.
            code = getattr(exc, "code", "failed")
            if code not in {s.value for s in TaskStatus}:
                code = "failed"
            messages = {
                "configuration_error": "A required service is not configured. Check the local environment setup.",
                "provider_limit": "The discovery provider has reached a usage limit. Please try again later.",
                "source_unavailable": "The source could not be reached. Please try again later.",
            }
            return task.finish(code, messages.get(code, "The search could not finish. Please try again."))
        finally:
            diagnostics.record('agent_total', started)
            task.stage_summary = diagnostics.summary(task.diagnostics)
            # No query, URL, document contents, owner, credentials or exception text.
            diagnostics.logger.info(json.dumps({'event': 'search_finished', 'request_id': task.id,
                'status': str(task.status), 'cache_hit': task.cache_hit,
                'provider_usage': task.provider_usage, 'stages': task.stage_summary}))
            diagnostics.reset(trace_token)
            end_page_reads(page_token)
            end_inspections(inspection_token)

    async def _run(self, task: Task) -> Task:
        interpretation_started = time.perf_counter()
        task.note("Interpreting the company, reporting period, and language.")
        from src.tools.jurisdiction import query_jurisdiction
        parse_query, countries = query_jurisdiction(task.query)
        if len(countries) > 1:
            task.clarification = Clarification(question='Which single issuer country of incorporation or domicile should I use?')
            return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
        parsed = parse_request(parse_query)
        if parsed.request and countries:
            parsed.request.country = countries[0]
            if parsed.clarification and parsed.clarification.choices:
                parsed.clarification.choices = [f"{task.query.strip()} latest"]
        if parsed.clarification and not (parsed.request and task.filters.period_end_year is not None
                                         and parsed.request.period_end_year is None):
            task.interpreted_request = parsed.request
            task.clarification = parsed.clarification
            return task.finish(TaskStatus.CLARIFICATION, parsed.clarification.question)
        request = parsed.request
        if parsed.needs_model:
            if self.groq is None or not self.settings.groq_api_key:
                task.clarification = Clarification(question="Please give the company name and reporting year, such as ‘Acme 2024 annual report’.")
                return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
            try:
                payload = await self._call_provider(task, "groq", lambda: self.groq.interpret(task.query))
                request = ReportRequest.model_validate(payload)
                request = ReportRequest.model_validate({**request.model_dump(), **parsed.explicit})
                if countries:
                    request.country = countries[0]
            except (ValidationError, ValueError, TypeError):
                task.clarification = Clarification(question="I couldn't confidently interpret that request. Which company and reporting year do you mean?")
                return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
        if request is not None:
            request, conflicts = merge_constraints(task.query, request, task.filters)
            task.interpreted_request = request
            task.constraint_conflicts = conflicts
            if conflicts:
                question = 'The request and filters conflict: ' + '; '.join(conflicts) + '. Correct the request or filters, then continue.'
                task.clarification = Clarification(question=question)
                return task.finish(TaskStatus.CLARIFICATION, question)
            task.applied_constraints = request.model_dump(exclude={'company_query', 'report_type', 'latest'}, exclude_none=True)
        if request is None or (not request.latest and request.period_end_year is None):
            task.clarification = Clarification(question="Which reporting year should I find?")
            return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
        task.interpreted_request = request
        diagnostics.record('interpretation', interpretation_started)
        # Even different wording is coordinated before identity/discovery work.
        preliminary_key = request.key(normalize_company(request.company_query))
        self._lock_users[preliminary_key] = self._lock_users.get(preliminary_key, 0) + 1
        lock = self._locks.setdefault(preliminary_key, asyncio.Lock())
        lock_started = time.perf_counter()
        try:
            async with lock:
                diagnostics.record('query_lock_wait', lock_started)
                now = time.monotonic()
                self._recent_outcomes = {k: v for k, v in self._recent_outcomes.items() if v[0] > now}
                recent = self._recent_outcomes.get(preliminary_key)
                if recent and not task.bypass_report_cache:
                    # Another worker may have published a verified report since this miss.
                    # Check exact memory without adding semantic/provider work.
                    matches = await self.catalog.resolve_company(request.company_query)
                    if len(matches) == 1:
                        cached = await self._cached(task, matches[0], request, exact_only=True)
                        if cached:
                            self._recent_outcomes.pop(preliminary_key, None)
                            return cached
                    expires, outcome = recent
                    task.recent_outcome_hit = True
                    task.retry_after_seconds = max(1, math.ceil(expires - now))
                    task.official_report_pages = outcome['official_report_pages']
                    return task.finish(outcome['status'], outcome['message'] +
                        f" This recent unresolved result is reused for {task.retry_after_seconds} seconds to avoid repeated provider calls. Select Search live sources again to retry now.")
                self._recent_outcomes.pop(preliminary_key, None)
                result = await self._resolve_and_find(task, request, preliminary_key)
                self._remember_unresolved(result)
                return result
        finally:
            self._lock_users[preliminary_key] -= 1
            if not self._lock_users[preliminary_key]:
                del self._locks[preliminary_key]
                del self._lock_users[preliminary_key]

    def _remember_unresolved(self, task):
        ttl = getattr(self.settings, 'unresolved_retry_seconds', 120)
        request = task.interpreted_request
        if not request or not ttl or task.status not in {TaskStatus.NOT_FOUND, TaskStatus.COULD_NOT_VERIFY}:
            return
        # Availability and technical failures are not reusable content decisions.
        if task.status == TaskStatus.SOURCE_UNAVAILABLE or any(
                row.get('status') in {'source_unavailable', 'cancelled'} or row.get('reason_code') == 'verification_technical_failure'
                for row in task.completed_actions):
            return
        key = request.key(normalize_company(request.company_query))
        if len(self._recent_outcomes) >= 256:
            self._recent_outcomes.pop(next(iter(self._recent_outcomes)))
        self._recent_outcomes[key] = (time.monotonic() + ttl, {
            'status': task.status, 'message': task.message,
            'official_report_pages': [dict(page) for page in task.official_report_pages]})
        task.retry_after_seconds = ttl

    async def _resolve_and_find(self, task, request, preliminary_key):
        started = time.perf_counter()
        companies = await self.catalog.resolve_company(request.company_query)
        diagnostics.record('company_lookup', started, matches=len(companies))
        # Collapse duplicate catalogue rows only when normalized legal identity AND official domains agree.
        unique = {}
        for candidate in companies:
            identity = (normalize_company(candidate.name), tuple(sorted(candidate.official_domains)))
            unique.setdefault(identity, candidate)
        companies = list(unique.values())
        if not companies and self.embedder and self.settings.enable_embeddings and hasattr(self.catalog, "suggest_companies"):
            vector = await self._embed(task, self._metadata(request.company_query, request))
            if vector:
                suggestions = await self.catalog.suggest_companies(vector, request)
                suggestions = [c for c in suggestions if max(
                    SequenceMatcher(None, normalize_company(request.company_query), normalize_company(n)).ratio()
                    for n in [c.name, *c.aliases]) >= 0.82]
                if suggestions:
                    task.clarification = Clarification(
                        question="These catalogue companies may match. Which company do you mean?",
                        choices=[self._choice(company.name, request) for company in suggestions[:5]],
                    )
                    # Suggestions remain optional; absence from memory never blocks discovery.
                    task.note("Possible catalogue names found; checking the requested company on live sources first.")
        if len(companies) > 1:
            task.clarification = Clarification(
                question="Which company do you mean?",
                choices=[self._choice(c.name, request) for c in companies[:5]],
            )
            return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
        company = companies[0] if companies else None
        # Identity becoming known must not change the lease namespace mid-search.
        key = request.key(normalize_company(company.name)) if company else preliminary_key
        lease_key = hashlib.sha256(key.encode()).hexdigest()
        async with self.catalog.lease(lease_key) as acquired:
            if not acquired:
                task.note("Another search is checking this report. Waiting for its verified result.")
                # Bounded by the outer wall-clock timeout; a failed owner does not poison future attempts.
                while True:
                    await asyncio.sleep(0.5)
                    matches = await self.catalog.resolve_company(request.company_query)
                    if len(matches) == 1:
                        cached = await self._cached(task, matches[0], request)
                        if cached:
                            return cached
                    async with self.catalog.lease(lease_key) as retry_acquired:
                        if retry_acquired:
                            return await self._find(task, request, matches[0] if len(matches) == 1 else company)
            return await self._find(task, request, company)

    async def _find(self, task, request, company):
        if company:
            task.company = company
            cached = await self._cached(task, company, request)
            if cached:
                return cached
        else:
            task.note("Resolving the company's official investor website.")
        period = "latest" if request.latest else (
            f"{request.period_start_year}-{request.period_end_year}" if request.period_start_year else str(request.period_end_year)
        )
        queries = deque([
            f'"{request.company_query}" {period} annual report official investor relations',
            f'{discovery_name(request.company_query)} annual reports investor financial statements {period} PDF',
            f'"{request.company_query}" official website investor relations',
        ])
        native_terms = {"tr": "faaliyet raporu konsolide finansal tablolar", "ar": "التقرير السنوي القوائم المالية", "ja": "有価証券報告書 連結財務諸表"}
        if request.language in native_terms:
            queries[0] = f'"{request.company_query}" {period} {native_terms[request.language]} PDF'
            queries[1] = f'"{request.company_query}" {period} {native_terms[request.language]} official'
        if request.country:
            from src.tools.jurisdiction import COUNTRIES
            queries = deque(f'{query} {COUNTRIES.get(request.country, request.country)} issuer incorporated' for query in queries)
        pending: deque[Action] = deque()
        seen: set[str] = set()
        rejected_content_urls: set[str] = set()
        rejected = False
        unavailable = False
        verified: list[Report] = []
        provider_failure = None
        incomplete = False
        steps_since_search = 0
        source_retries = 0
        early_query_used = False
        while len(task.completed_actions) < self.settings.max_tool_steps:
            # Reserve opportunities for alternate queries instead of consuming the
            # entire budget on one broad page's unrelated downloads/navigation.
            if queries and steps_since_search >= 5 and not any(a.kind == 'search' for a in pending):
                pending.appendleft(Action(kind="search", argument=queries.popleft()))
            if not pending:
                if not queries:
                    break
                pending.append(Action(kind="search", argument=queries.popleft()))
            action = pending.popleft()
            if action.kind == "fetch" and action.argument in rejected_content_urls:
                continue
            if action.key() in seen:
                continue
            seen.add(action.key())
            task.completed_actions.append({"kind": action.kind, "argument": action.argument, "status": "running"})
            record = task.completed_actions[-1]
            action_started = time.perf_counter()
            if action.kind != "search":
                steps_since_search += 1
            try:
                if action.kind == "search":
                    steps_since_search = 0
                    task.note("Searching for official annual report sources.")
                    hits = await self._call_provider(task, "exa", lambda: self.search.search(action.argument))
                    diagnostics.record('candidate_count', time.perf_counter(), count=len(hits),
                                       unique_count=len({hit.url for hit in hits}))
                    contexts = {hit.url: {"anchor_text": hit.title} for hit in hits}
                    positions = {url: i for i, url in enumerate(self._rank_links([hit.url for hit in hits], request, contexts, company))}
                    ordered = sorted(hits, key=lambda hit: positions[hit.url])
                    for hit in ordered[:12]:
                        authority = filing_authority(hit.url)
                        eligible = bool(authority or (company and self._on_domain(hit.url, company))
                                        or ((not company or not company.official_domains)
                                            and self._plausible_domain(hit.url, request.company_query)))
                        # A native/alias issuer match can propose HTML inspection,
                        # never a direct PDF or a trusted company domain.
                        publisher_proposal = (not eligible and not self._is_pdf(hit.url)
                            and identity_match(hit.title + ' ' + getattr(hit, 'text', ''), Company(name=request.company_query)))
                        task.candidates.append({"url": hit.url, "title": hit.title,
                                                "rank": positions[hit.url] + 1,
                                                "query": action.argument,
                                                "source_resolution": "filing_authority" if authority else "company_domain_proposal" if eligible else "publisher_inspection_proposal" if publisher_proposal else "unresolved_source_identity",
                                                "requested_document_type": request.report_type,
                                                "detected_document_type": "unknown"})
                        if eligible or publisher_proposal:
                            pending.append(Action(kind="fetch" if self._is_pdf(hit.url) else "inspect", argument=hit.url))
                        elif identity_match(hit.title + " " + getattr(hit, "text", ""), Company(name=request.company_query)):
                            rejected = True
                    contexts = {c["url"]: c.get("link_context") or {"anchor_text": c.get("title", "")}
                                for c in task.candidates}
                    ranked = self._rank_links([a.argument for a in pending], request, contexts, company)
                    positions = {url: i for i, url in enumerate(ranked)}
                    pending = deque(sorted(pending, key=lambda a: positions[a.argument]))
                elif action.kind == "inspect":
                    proposed = company.model_copy(deep=True) if company else Company(
                        id=str(uuid5(NAMESPACE_URL, normalize_company(request.company_query))),
                        name=request.company_query,
                        aliases=[request.company_query],
                        official_domains=[urlsplit(action.argument).hostname or ""] if self._plausible_domain(action.argument, request.company_query) else [],
                    )
                    task.note("Checking company identity and links on an official page.")
                    page = await self.inspector.inspect(action.argument, proposed)
                    if getattr(page, "resource_failures", []):
                        record["resource_failures"] = page.resource_failures
                    if not page.official:
                        rejected = True
                        record["status"] = "rejected"
                        continue
                    if (re.search(r"annual|integrated|registration", page.title, re.I)
                            and (request.latest or str(request.period_end_year) in page.text)):
                        if len(task.official_report_pages) < 3 and page.url not in {item['url'] for item in task.official_report_pages}:
                            task.official_report_pages.append({"url": page.url, "title": page.title})
                    if not company or (not company.official_domains and getattr(page, 'publisher_evidence', {})):
                        company = proposed
                        if getattr(page, "resolved_company_name", None):
                            company.name = page.resolved_company_name
                            task.note(f"The official page identifies the company as {company.name}.")
                        domain = DOMAIN_PARTS(urlsplit(page.url).hostname or "")
                        if domain.top_domain_under_public_suffix:
                            company.official_domains = [domain.top_domain_under_public_suffix]
                        company.identity_evidence = {
                            "source_page": page.url, "title": page.title,
                            "requested_name": request.company_query, "resolved_name": company.name,
                            "method": "company-matching domain and inspected company/investor page",
                            "checked_at": utcnow().isoformat(),
                        }
                        if getattr(page, 'publisher_evidence', {}):
                            company.identity_evidence = page.publisher_evidence
                            company.aliases = list(dict.fromkeys([*company.aliases, *page.publisher_evidence.get('aliases', [])]))
                        company = await self.catalog.save_company(company) or company
                        task.company = company
                        cached = await self._cached(task, company, request)
                        if cached:
                            return cached
                    urls = self._rank_links(page.pdf_links, request, getattr(page, "link_contexts", {}))
                    task.candidates.extend({"url": url, "link_context": getattr(page, "link_contexts", {}).get(url),
                                            "requested_document_type": request.report_type,
                                            "detected_document_type": "unknown"} for url in urls[:12])
                    if request.latest and len(urls) > 12:
                        incomplete = True
                    # Retain the inspected page's link evidence; fetcher rechecks every destination.
                    for url in reversed(urls[:12]):
                        pending.appendleft(Action(kind="fetch", argument=url, source_page=page.url, source_links=page.pdf_links))
                    # Search hits already provided a useful direct PDF on this verified company domain.
                    for candidate in reversed(task.candidates):
                        if self._is_pdf(candidate["url"]) and self._on_domain(candidate["url"], company):
                            pending.append(Action(kind="fetch", argument=candidate["url"]))
                    for url in self._rank_links(getattr(page, "page_links", []), request, getattr(page, "link_contexts", {}))[:6]:
                        if self._on_domain(url, company):
                            pending.append(Action(kind="inspect", argument=url))
                    # Re-rank the combined queue, so an inspected page's unrelated downloads do
                    # not exhaust the budget before a matching direct provider hit is checked.
                    contexts = {c["url"]: c.get("link_context") or {"anchor_text": c.get("title", "")}
                                for c in task.candidates}
                    contexts.update(getattr(page, "link_contexts", {}))
                    ranked = self._rank_links([a.argument for a in pending], request, contexts, company)
                    positions = {url: i for i, url in enumerate(ranked)}
                    pending = deque(sorted(pending, key=lambda a: positions[a.argument]))
                    # A verified issuer page with no document links is a discovery
                    # dead end for this query. Give the existing alternate query
                    # one early turn before slow generic navigation consumes time.
                    if not urls and queries and not early_query_used and not request.latest:
                        early_query_used = True
                        pending.appendleft(Action(kind='search', argument=queries.popleft()))
                        task.note('The official page has no report downloads. Searching the next report query before continuing navigation.')
                elif action.kind == "fetch":
                    proposed = company or Company(id=str(uuid5(NAMESPACE_URL, normalize_company(request.company_query))),
                        name=request.company_query, aliases=[request.company_query],
                        official_domains=[] if filing_authority(action.argument) else [DOMAIN_PARTS(urlsplit(action.argument).hostname or '').top_domain_under_public_suffix])
                    task.note("Checking PDF contents, company, reporting period, language, and provenance.")
                    checked = await self.verifier.verify(
                        action.argument, proposed, request,
                        source_page=action.source_page, source_links=action.source_links,
                    )
                    if checked.evidence.get('fetch_response'):
                        record['fetch_response'] = checked.evidence['fetch_response']
                    if not company:
                        # A discovered public PDF can establish the same domain/name
                        # evidence as HTML, but only AFTER full identity verification.
                        proposed.identity_evidence = {"source_page": checked.url,
                            "title": checked.evidence.get("detected_document_title", ""),
                            "method": "verified issuer identity in authority filing" if filing_authority(checked.url) else "company-matching domain and verified full annual-report PDF",
                            "checked_at": utcnow().isoformat()}
                        company = await self.catalog.save_company(proposed) or proposed
                        task.company = company
                    report = Report(
                        id=str(uuid5(NAMESPACE_URL, f"{company.id}:annual_report:{checked.period}:{checked.language}")),
                        company_id=company.id, company_name=company.name,
                        period=checked.period, period_end_year=checked.period_end_year,
                        language=checked.language, pdf_url=checked.url, source_page=action.source_page,
                        evidence=checked.evidence, sha256=checked.sha256,
                    )
                    task.verification_outcomes.append({"url": action.argument, "verified": True,
                                                       "detected_document_type": checked.evidence.get("detected_document_type")})
                    verified.append(report)
                    if not request.latest:
                        record["status"] = "verified"
                        if (request.financial_scope == 'prefer_consolidated'
                                and report.evidence.get('financial_statement_scope') == 'standalone'):
                            if task._verified_fallback is None:
                                report.evidence['scope_preference_policy'] = 'Complete standalone report verified; one bounded consolidated discovery pass attempted.'
                                task._verified_fallback = report
                                if task.provider_usage['exa'] < 3:
                                    queries.clear()
                                    pending.appendleft(Action(kind='search', argument=f'"{request.company_query}" {period} consolidated annual report {request.language} PDF'))
                                    task.note('A complete standalone report passed. Checking for a complete consolidated report within the existing budget.')
                                    continue
                            else:
                                continue
                        return await self._publish(task, report)
                record["status"] = "completed"
            except BudgetExceeded:
                # Publish an already verified fallback only while the task deadline
                # and catalogue lease still cover the write.
                if task._verified_fallback:
                    record["status"] = "limit_reached"
                    break
                raise
            except CatalogueError:
                record.update(status="source_unavailable", reason_code="catalogue_unavailable")
                raise
            except Exception as exc:
                code = getattr(exc, "code", "could_not_verify")
                record["status"] = code
                if not isinstance(exc, (VerificationError, ProviderError)):
                    record['reason_code'] = 'verification_technical_failure'
                    record['reason'] = 'Verification could not complete because of a technical failure.'
                if isinstance(exc, (VerificationError, ProviderError)):
                    record["reason"] = str(exc)
                    record['reason_code'] = getattr(exc, 'reason_code', code)
                if getattr(exc, "html_url", None):
                    pending.appendleft(Action(kind="inspect", argument=exc.html_url))
                    # HTML is already cached for this task; changing provenance
                    # cannot turn these same bytes into a PDF. Inspect its links once.
                    rejected_content_urls.add(action.argument)
                if getattr(exc, 'fetch_response', None):
                    record['fetch_response'] = exc.fetch_response
                if getattr(exc, 'document_format', None):
                    task.non_pdf_downloads.append({"url": action.argument, "format": exc.document_format})
                    rejected_content_urls.add(action.argument)
                if (action.kind == "fetch" and isinstance(exc, VerificationError)
                        and (company is not None or not str(exc).startswith("The PDF's opening"))
                        and not str(exc).startswith("The PDF cover requires") and str(exc).startswith((
                    "Wrong document type:", "The PDF cover", "Incomplete annual report:",
                    "The PDF's reporting period", "The PDF's content language", "The PDF's opening", "Report extract:",
                ))):
                    rejected_content_urls.add(action.argument)
                if code == "configuration_error":
                    raise
                if code == "provider_limit":
                    provider_failure = code
                    break
                if code == "source_unavailable":
                    unavailable = True
                    if (getattr(exc, 'retryable', False) and action.kind in {'fetch', 'inspect'}
                            and source_retries < min(1, self.settings.max_retries)):
                        source_retries += 1
                        record['retry_scheduled'] = True
                        seen.discard(action.key())
                        pending.appendleft(action)
                        task.note("A connection failed. Retrying once within the existing search budget.")
                        continue
                    task.note("A source was unavailable. Trying another discovery path.")
                elif action.kind == "fetch" or code == "could_not_verify":
                    rejected = True
                    task.verification_outcomes.append({"url": action.argument, "verified": False,
                                                       "reason_code": record.get('reason_code', code),
                                                       "reason": str(exc) if isinstance(exc, VerificationError) else record.get('reason', code)})
                    task.note("That candidate did not pass verification. Checking another source.")
                else:
                    unavailable = True
                    task.note("A source was unavailable. Trying another discovery path.")
                # The queue already ranks evidence. A model must not promote a
                # low-relevance download ahead of report/archive discovery.
            finally:
                record['elapsed_ms'] = round((time.perf_counter() - action_started) * 1000, 2)
                if record.get('status') == 'running':
                    record['status'] = 'cancelled'
        if task._verified_fallback:
            return await self._publish(task, task._verified_fallback)
        if verified and request.latest:
            # Require a complete bounded discovery pass: a partial search cannot certify latest.
            if pending or queries or provider_failure or incomplete:
                return task.finish(TaskStatus.LIMIT_REACHED, "A report was found, but the search could not confirm it is the latest. Please request a specific year.")
            if unavailable or rejected:
                return task.finish(TaskStatus.COULD_NOT_VERIFY, "A report was found, but an unavailable or unverified candidate prevents confirming the latest period. Please request a specific year.")
            newest = max(verified, key=lambda report: (
                report.period_end_year, report.evidence.get("financial_statement_scope") == "consolidated"))
            newest.evidence["latest_checked_at"] = utcnow().isoformat()
            newest.evidence["latest_search_constraints"] = request.model_dump(include={"financial_scope", "country"})
            newest.evidence["latest_policy"] = "newest verified period across completed official-source discovery"
            return await self._publish(task, newest)
        if provider_failure:
            return task.finish(provider_failure, "The discovery provider reached its usage limit. Please try again later.")
        if len(task.completed_actions) >= self.settings.max_tool_steps and (pending or queries):
            raise BudgetExceeded()
        if rejected:
            return self._finish_unverified(task, TaskStatus.COULD_NOT_VERIFY, "Candidates were found, but their company, period, language, PDF content, or official provenance could not be verified.")
        if unavailable:
            return task.finish(TaskStatus.SOURCE_UNAVAILABLE, "The official sources were unavailable. Please try again later.")
        if task.clarification:
            return task.finish(TaskStatus.CLARIFICATION, task.clarification.question)
        return task.finish(TaskStatus.NOT_FOUND, "No matching official annual report was found. Try the full legal company name or another reporting year.")

    @staticmethod
    def _finish_unverified(task, status, message):
        if any(row.get('reason_code') == 'verification_technical_failure' for row in task.completed_actions):
            message = 'Verification could not complete for some candidates because of a technical failure. No matching report was verified; try again.'
        content_failures = [row for row in task.completed_actions
                            if row.get('fetch_response', {}).get('pdf_signature') and row.get('status') == 'could_not_verify']
        financial_failures = [row['reason'] for row in task.verification_outcomes
                              if row.get('reason', '').startswith('Incomplete annual report:')]
        if financial_failures:
            message += ' ' + financial_failures[0]
        elif task.candidates and not task.verification_outcomes and all(
                row.get('source_resolution') == 'unresolved_source_identity' for row in task.candidates):
            message = ('Matching search candidates were found, but the official issuer domain or a supported filing authority '
                       'could not be established. Try a documented alternative company name while retaining the requested report language.')
        blocked = any(action.get('status') == 'source_unavailable' for action in task.completed_actions)
        interrupted_downloads = [row for row in task.completed_actions
            if row.get('kind') in {'fetch', 'revalidate'} and row.get('status') == 'source_unavailable'
            and row.get('reason_code') in {'http_timeout', 'http_connection_failed'}]
        if interrupted_downloads:
            status = TaskStatus.SOURCE_UNAVAILABLE
            timed_out = any(row.get('reason_code') == 'http_timeout' for row in interrupted_downloads)
            message = ('Some PDF downloads timed out.' if timed_out else 'Some PDF downloads could not connect.')
            message += ' No matching annual report was verified; those documents could not be checked.'
            if content_failures:
                message += ' Other downloaded candidates failed the annual financial-report checks.'
            message += ' Retry the same request later; your filters remain in force.'
        elif content_failures:
            status = TaskStatus.COULD_NOT_VERIFY
            message = ('PDFs were downloaded, but none passed the requested annual financial-report checks. '
                       + (financial_failures[0] if financial_failures else content_failures[0].get('reason', '')))
            if blocked:
                message += ' Some other sources were also unavailable.'
            message += ' Try another reporting year or a documented company name; explicit filters remain in force.'
        elif blocked:
            status, message = TaskStatus.SOURCE_UNAVAILABLE, 'Some official sources were unavailable within the search limits. No matching annual-report PDF could be verified.'
            failures = [row for row in task.completed_actions if row.get('status') == 'source_unavailable']
            if any('HTTP 403' in row.get('reason', '') for row in failures):
                message += ' A source denied access (HTTP 403). Try again later or use the official report page.'
            elif any(row.get('reason_code') == 'http_timeout' for row in failures):
                message += ' Document requests timed out. Try live sources again later.'
            elif any(row.get('reason_code') == 'http_connection_failed' for row in failures):
                message += ' A connection could not be established. Try live sources again later.'
        if task.non_pdf_downloads:
            formats = ', '.join(sorted({item['format'] for item in task.non_pdf_downloads}))
            message += f' Official downloads encountered included {formats}, not a verified PDF.'
            if task.official_report_pages:
                message += ' The official report page is available separately below.'
        return task.finish(status, message)

    async def _choose(self, task, pending):
        allowed = [a.model_dump() for a in list(pending)[:8]]
        try:
            selection = await self._call_provider(task, "groq", lambda: self.groq.choose_action(
                {"request": task.interpreted_request.model_dump(), "failed_candidates": len(task.verification_outcomes)}, allowed,
            )
            )
            selected = Action.model_validate(selection)
            # A model cannot invent a URL, source page, or tool argument.
            if selected.model_dump() in allowed:
                pending.remove(selected)
                pending.appendleft(selected)
        except BudgetExceeded:
            raise
        except Exception:
            task.note("Continuing with the next approved source.")

    def _provider(self, task, provider):
        if task.provider_usage["exa"] + task.provider_usage["groq"] >= self.settings.max_provider_calls:
            raise BudgetExceeded()
        task.provider_usage[provider] += 1

    @diagnostics.timed('provider')
    async def _call_provider(self, task, provider, call):
        for attempt in range(self.settings.max_retries + 1):
            self._provider(task, provider)
            started = time.perf_counter()
            try:
                return await call()
            except Exception as exc:
                if getattr(exc, "code", None) != "source_unavailable" or attempt >= self.settings.max_retries:
                    raise
                task.note("A provider had a temporary error. Retrying within the search limit.")
                backoff_started = time.perf_counter()
                await asyncio.sleep(min(0.25 * (2 ** attempt), 2))
                diagnostics.record('retry_backoff', backoff_started, provider=provider)
            finally:
                diagnostics.record('provider_attempt', started, provider=provider, attempt=attempt + 1)

    @diagnostics.timed('catalogue')
    async def _cached(self, task, company, request, exact_only=False):
        if task.bypass_report_cache:
            task.note("Report cache explicitly bypassed; performing live discovery and PDF verification.")
            return None
        task.note("Checking the shared verified report catalogue.")
        report = await self.catalog.exact(company.id, request)
        if not report and not exact_only and self.embedder and self.settings.enable_embeddings:
            vector = await self._embed(task, self._metadata(company.name, request))
            if vector:
                matches = await self.catalog.semantic(vector, company.id, request)
                report = next((r for r in matches if self._matches(r, company, request)), None)
        if not report or not self._matches(report, company, request):
            return None
        now = utcnow()
        verified_at = report.verified_at
        if isinstance(verified_at, str):
            verified_at = datetime.fromisoformat(verified_at)
        if verified_at.tzinfo is None:
            verified_at = verified_at.replace(tzinfo=timezone.utc)
        fresh = (current_verification(report.evidence)
                 and 0 <= (now - verified_at).total_seconds() <= self.settings.report_freshness_hours * 3600)
        if request.latest:
            if report.evidence.get("latest_search_constraints") != request.model_dump(include={"financial_scope", "country"}):
                return None
            try:
                latest_at = datetime.fromisoformat(report.evidence["latest_checked_at"])
                fresh = fresh and 0 <= (now - latest_at).total_seconds() <= self.settings.latest_freshness_hours * 3600
            except (KeyError, ValueError, TypeError):
                return None
        if not fresh:
            if request.latest:
                return None
            task.note("Rechecking a stale catalogue PDF and its provenance.")
            if any(row.get('kind') == 'revalidate' and row.get('argument') == report.pdf_url
                   for row in task.completed_actions):
                return None
            if len(task.completed_actions) >= self.settings.max_tool_steps:
                raise BudgetExceeded()
            record = {"kind": "revalidate", "argument": report.pdf_url, 'status': 'running'}
            task.completed_actions.append(record)
            report = report.model_copy(deep=True)
            started = time.perf_counter()
            try:
                links = []
                if report.source_page:
                    page = await self.inspector.inspect(report.source_page, company)
                    if not page.official:
                        record['status'] = 'could_not_verify'
                        return None
                    links = page.pdf_links
                checked = await self.verifier.verify(report.pdf_url, company, request, source_page=report.source_page, source_links=links)
                refreshed = report.model_copy(update={
                    "pdf_url": checked.url, "sha256": checked.sha256, "evidence": checked.evidence,
                    "period": checked.period, "period_end_year": checked.period_end_year,
                    "language": checked.language, "verified_at": now,
                })
                if not self._matches(refreshed, company, request) or refreshed.period != report.period:
                    record["status"] = "could_not_verify"
                    return None
                report = await self.catalog.refresh_report(report, refreshed)
                record['status'] = 'verified'
            except CatalogueError:
                record.update(status="source_unavailable", reason_code="catalogue_unavailable")
                raise
            except Exception as exc:
                record['status'] = getattr(exc, 'code', 'could_not_verify')
                record['reason_code'] = getattr(exc, 'reason_code',
                    'source_unavailable' if isinstance(exc, ProviderError) else 'verification_technical_failure')
                task.verification_outcomes.append({"url": report.pdf_url, "verified": False,
                    "reason": str(exc) if isinstance(exc, VerificationError) else "Cached PDF revalidation failed",
                    'reason_code': record['reason_code'],
                    "cached": True})
                if (isinstance(exc, VerificationError) and getattr(exc, 'fetch_response', {}).get('pdf_signature')
                        and hasattr(self.catalog, "quarantine_report")):
                    await self.catalog.quarantine_report(report, task.verification_outcomes[-1]["reason"])
                return None
            finally:
                record['elapsed_ms'] = round((time.perf_counter() - started) * 1000, 2)
                diagnostics.record('cache_revalidation', started, status=record['status'])
        task.company = company
        task.report = report
        task.cache_hit = True
        return task.finish(TaskStatus.COMPLETED, "Found a matching report in the verified catalogue.")

    @diagnostics.timed('catalogue_publish')
    async def _publish(self, task, report):
        if task.interpreted_request and not report_matches_constraints(report, task.interpreted_request):
            return task.finish(TaskStatus.COULD_NOT_VERIFY, 'The PDF does not establish all explicit search constraints. No matching report was verified.')
        task.clarification = None
        if self.embedder and self.settings.enable_embeddings:
            report.embedding = await self._embed(task, f"{report.company_name} annual report {report.period} {report.language}")
        task.report = await self.catalog.save_report(report) or report
        return task.finish(TaskStatus.COMPLETED, "Verified the official annual report and its reporting period.")

    @diagnostics.timed('embedding')
    async def _embed(self, task, text):
        if task.interpreted_request and (task.interpreted_request.language != "en" or any(
                character.isalpha() and 'LATIN' not in unicodedata.name(character, '')
                for character in task.interpreted_request.company_query)):
            task.note("English-only semantic embeddings skipped; using exact identity and live discovery for this language.")
            return None
        try:
            task.provider_usage["embedding"] += 1
            if inspect.iscoroutinefunction(self.embedder.embed):
                return await self.embedder.embed(text)
            return await asyncio.to_thread(self.embedder.embed, text)
        except Exception:
            task.note("Semantic lookup is unavailable; exact catalogue matching remains available.")
            return None

    @staticmethod
    def _matches(report, company, request):
        if not report_matches_constraints(report, request):
            return False
        if report.company_id != company.id or report.report_type != request.report_type or report.language != request.language:
            return False
        if not request.latest and report.period_end_year != request.period_end_year:
            return False
        if request.period_start_year is not None:
            normalized = re.sub(r"\D", "", report.period)
            if normalized != f"{request.period_start_year}{request.period_end_year}":
                return False
        return True

    @staticmethod
    def _metadata(company, request):
        return f"{company} annual report {request.period_end_year or 'latest'} {request.language}"

    @staticmethod
    def _choice(company, request):
        period = "latest" if request.latest else (
            f"FY {request.period_start_year}-{request.period_end_year}" if request.period_start_year else str(request.period_end_year)
        )
        language = next((name for name, code in LANGUAGES.items() if code == request.language), request.language)
        suffix = f" in {language}" if request.language != "en" else ""
        if request.financial_scope != 'prefer_consolidated':
            suffix += f' {request.financial_scope}'
        if request.country:
            from src.tools.jurisdiction import COUNTRIES
            suffix += f" country: {COUNTRIES.get(request.country, request.country)}"
        return f"{company} {period} annual report{suffix}"

    @staticmethod
    def _is_pdf(url):
        return urlsplit(url).path.lower().endswith(".pdf")

    @staticmethod
    def _on_domain(url, company):
        host = (urlsplit(url).hostname or "").lower()
        return any(host == d.lower() or host.endswith("." + d.lower()) for d in company.official_domains)

    @staticmethod
    def _plausible_domain(url, name):
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            return False
        normalized = normalize_company(name)
        # A domain resemblance is only a proposal. Inspected page and PDF evidence must also agree.
        domain = DOMAIN_PARTS(parts.hostname.lower())
        stem = re.sub(r"[^a-z0-9]", "", domain.domain)
        stems = {stem, re.sub(r"(?:plc|ltd|inc|limited)$", "", stem)}
        first = normalize_company(re.sub(r"^the\s+", "", name, flags=re.I).split()[0])
        words = re.findall(r"[^\W_]+", name.casefold(), re.UNICODE)
        initials = {"".join(w[0] for w in words),
                    "".join(w[0] for w in words if w not in {"the", "of", "and"}),
                    "".join(w[0] for w in words if w not in {"the", "of", "and", "limited", "ltd", "plc", "inc", "corporation"})}
        return len(normalized) >= 3 and (normalized in stems or
            (len(first) >= 3 and first in stems) or
            any(len(initial) >= 3 and initial in stems for initial in initials) or
            (len(normalized) >= 10 and SequenceMatcher(None, normalized, stem).ratio() >= 0.92))

    @staticmethod
    def _rank_links(links, request, contexts=None, company=None):
        started = time.perf_counter()
        def score(url):
            context = (contexts or {}).get(url, {})
            label = " ".join(str(context.get(key, "")) for key in ("anchor_text", "row_text"))
            text = label + " " + unquote(url)
            # Parent folders such as /results/annual-reports/ describe a library,
            # not the document. Rank identity from this link's label and filename.
            document_label = label + " " + unquote(urlsplit(url).path.rsplit("/", 1)[-1])
            words = re.sub(r"[-_+]", " ", document_label)
            wrong = bool(re.search(r"sustainability|sustentabilidad|sürdürülebilirlik|\besg\b|brsr|extract|presentation|interim|\bcsr\b|prospectus|fact.?sheet|equity.?story|press.?conference|press.?release|transcript|trading.?statement|gender.?pay|subscription.?notice|bond.?note", words, re.I))
            annual = bool(re.search(r"annual.{0,12}(?:report|account|financial)|integrated|registration|\burd\b|ar20|(?:10\s*k|20\s*f)(?:\b|20\d{2})|faaliyet.?rapor|التقرير السنوي|有価証券報告書", words, re.I)
                          or re.fullmatch(r"\s*annual\s*", label, re.I))
            if not annual and re.search(r'\b(?:q[1-4]|[1-4]q\d{0,2}|quarter(?:ly)?|half.year)\b', words, re.I):
                wrong = True
            periods = re.findall(r"(?<!\d)((?:19|20)\d{2})\s*[-/]\s*((?:19|20)\d{2}|\d{2})(?!\d)", label)
            ends = [int(end) if len(end) == 4 else int(start) // 100 * 100 + int(end) for start, end in periods]
            year = (2 if request.period_end_year in ends else -1) if ends and request.period_end_year else (
                int(str(request.period_end_year) in text) if request.period_end_year else 0)
            compact = re.search(r"/(?:ar|fy)(\d{2})(?:/|[._-]|$)", urlsplit(url).path, re.I)
            if compact and request.period_end_year:
                year = 1 if int(compact.group(1)) == request.period_end_year % 100 else -1
            years = re.findall(r"20\d{2}", url)
            newest = max(map(int, years), default=0) if request.latest else 0
            known_years = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", document_label)
            if not known_years:
                known_years = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", context.get('heading', ''))
                if request.period_end_year and str(request.period_end_year) in known_years:
                    year = max(year, 1)
            different_year = bool(request.period_end_year and known_years and str(request.period_end_year) not in known_years and year <= 0)
            navigation = bool(re.search(r"archive|financial.?(?:results|reports|publication)|annual.?reports|sec.?filings|investor.?relations|download.?center", words, re.I))
            quality = -2 if wrong else (3 if annual and year > 0 else 2 if annual or navigation else 1 if year > 0 else 0)
            if different_year or (compact and year < 0):
                quality -= 2
            # Publisher mentions are only proposals. Prefer issuer pages and their
            # inspected document links before news/mirrors, without trusting them as PDFs.
            source = context.get('source_page') or url
            official = Agent._on_domain(source, company) if company else Agent._plausible_domain(source, request.company_query)
            provenance = 2 if official else 1 if filing_authority(source) else 0
            return provenance, quality, year, newest
        result = sorted(dict.fromkeys(links), key=score, reverse=True)
        diagnostics.record('candidate_ranking', started, input_count=len(links), unique_count=len(result))
        return result

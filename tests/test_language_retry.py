import asyncio
from bs4 import BeautifulSoup

from src.agent.state import Company, Task, TaskStatus
from src.tools.publisher_identity import publisher_identity
from tests.test_agent import Search, make_agent, settings


def page(publisher='日本の製造株式会社', canonical='https://issuer.example/ir/'):
    return BeautifulSoup(f'<title>Annual report</title><meta property="og:site_name" content="{publisher}">'
        f'<link rel="canonical" href="{canonical}"><a href="/ir/annual">Reports</a>', 'html.parser')


def test_native_publisher_does_not_need_latin_domain_similarity():
    company = Company(name='日本の製造株式会社')
    evidence = publisher_identity(page(), 'https://issuer.example/ir/', company)
    assert evidence and evidence['kind'] == 'og:site_name'
    assert publisher_identity(page('Other News Agency'), 'https://issuer.example/ir/', company) is None
    assert publisher_identity(page(canonical='https://elsewhere.example/ir/'), 'https://issuer.example/ir/', company) is None


def test_verified_organization_alias_and_identifier_are_recorded():
    soup = page('Unrelated')
    tag = soup.new_tag('script', type='application/ld+json')
    tag.string = '{"@type":"Corporation","name":"日本の製造株式会社","alternateName":"Example Manufacturing","url":"https://issuer.example/","leiCode":"EXAMPLE-IDENTIFIER"}'
    soup.append(tag)
    evidence = publisher_identity(soup, 'https://issuer.example/ir/', Company(name='日本の製造株式会社'))
    assert 'Example Manufacturing' in evidence['aliases']
    assert evidence['identifiers']['leiCode'] == 'EXAMPLE-IDENTIFIER'
    known = Company(name='Verified Transliteration', identity_evidence={'identifiers': {'leiCode': 'EXAMPLE-IDENTIFIER'}})
    assert publisher_identity(soup, 'https://issuer.example/ir/', known)['identifier_match']
    known.identity_evidence['identifiers']['leiCode'] = 'DIFFERENT-ISSUER'
    assert publisher_identity(soup, 'https://issuer.example/ir/', known) is None


async def test_recent_unresolved_outcome_expires_and_explicit_fresh_bypasses():
    search = Search(urls=[])
    agent = make_agent(search=search, settings=settings(unresolved_retry_seconds=120))
    first = await agent.run('Acme 2022 annual report')
    assert first.status == TaskStatus.NOT_FOUND
    calls = search.calls
    second = await agent.run('Acme 2022 annual report')
    assert second.recent_outcome_hit and not second.cache_hit and second.report is None
    assert search.calls == calls and second.provider_usage['exa'] == 0
    fresh = await agent.run('Acme 2022 annual report', Task(bypass_report_cache=True))
    assert not fresh.recent_outcome_hit and search.calls > calls
    for key, (_, value) in list(agent._recent_outcomes.items()):
        agent._recent_outcomes[key] = (0, value)
    calls = search.calls
    await agent.run('Acme 2022 annual report')
    assert search.calls > calls


async def test_retry_keys_keep_language_period_and_scope_separate():
    agent = make_agent(search=Search(urls=[]), settings=settings(unresolved_retry_seconds=120))
    await agent.run('Acme 2022 annual report')
    for query in ['Acme 2023 annual report', 'Acme 2022 annual report in Japanese', 'Acme 2022 standalone annual report']:
        result = await agent.run(query)
        assert not result.recent_outcome_hit and result.provider_usage['exa'] > 0


async def test_deadline_failure_does_not_poison_immediate_retry():
    class Slow:
        calls = 0
        async def search(self, query):
            self.calls += 1
            await asyncio.sleep(1)
            return []
    search = Slow()
    agent = make_agent(search=search, settings=settings(max_elapsed_seconds=.03, unresolved_retry_seconds=120))
    result = await agent.run('Acme 2022 annual report')
    assert result.status == TaskStatus.LIMIT_REACHED
    repeated = await agent.run('Acme 2022 annual report')
    assert not repeated.recent_outcome_hit and search.calls == 2

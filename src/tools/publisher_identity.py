"""Publisher claims inspected on the page, independent of domain spelling.

Search snippets only propose inspection. A page must identify the requested issuer
as its publisher, declare a same-origin canonical URL, and expose investor links.
Article titles and mentions of companies do not establish publisher identity.
"""
import json
import re
from urllib.parse import urljoin, urlsplit


def publisher_identity(soup, url, company):
    from src.tools.inspector import identity_match

    address = urlsplit(url)
    if address.scheme != 'https':
        return None
    host = address.hostname
    canonical = soup.select_one('link[rel="canonical"]')
    if not canonical or urlsplit(urljoin(url, canonical.get('href', ''))).hostname != host:
        return None
    investor = re.compile(r'investor|(?:^|/)ir(?:/|$)|financial|securities-report|投資家|有価証券|المستثمر|التقارير', re.I)
    links = [urljoin(url, a.get('href', '')) for a in soup.select('a[href]')]
    if not any(urlsplit(link).hostname == host and investor.search(link) for link in links):
        return None
    claims = []
    site_name = soup.select_one('meta[property="og:site_name"]')
    if site_name:
        claims.append({'name': site_name.get('content', ''), 'kind': 'og:site_name', 'aliases': [], 'identifiers': {}})
    for script in soup.select('script[type="application/ld+json"]')[:10]:
        try:
            root = json.loads(script.string or script.get_text())
        except (ValueError, TypeError):
            continue
        nodes = root if isinstance(root, list) else [root]
        for node in list(nodes):
            if isinstance(node, dict):
                nodes.extend(node.get('@graph', []) if isinstance(node.get('@graph'), list) else [])
                if isinstance(node.get('publisher'), dict):
                    nodes.append(node['publisher'])
        for node in nodes[:40]:
            if not isinstance(node, dict) or str(node.get('@type')) not in {'Organization', 'Corporation'}:
                continue
            if not isinstance(node.get('url'), str) or urlsplit(urljoin(url, node['url'])).hostname != host:
                continue
            names = [node.get('name'), node.get('legalName'), node.get('alternateName')]
            names = [s for n in names for s in (n if isinstance(n, list) else [n]) if isinstance(s, str) and 2 <= len(s) <= 160]
            identifiers = {k: str(node[k])[:100] for k in ['leiCode', 'taxID', 'tickerSymbol'] if node.get(k)}
            for name in names:
                claims.append({'name': name, 'kind': 'Organization', 'aliases': names, 'identifiers': identifiers})
    for claim in claims:
        known_ids = company.identity_evidence.get('identifiers', {})
        common_ids = set(known_ids) & set(claim['identifiers'])
        if any(str(known_ids[key]) != claim['identifiers'][key] for key in common_ids):
            continue
        identifier_match = bool(common_ids)
        if identity_match(claim['name'], company) or identifier_match:
            return {'source_page': url, 'canonical': urljoin(url, canonical['href']),
                    'method': 'inspected publisher identity and same-origin investor navigation',
                    'identifier_match': identifier_match, **claim}
    return None

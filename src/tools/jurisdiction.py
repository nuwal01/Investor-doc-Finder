"""Issuer incorporation/domicile evidence, never inferred from currency or host."""
import re

from src.tools.inspector import identity_match

COUNTRIES = {'IN': 'India', 'GB': 'United Kingdom', 'FR': 'France', 'DE': 'Germany',
             'US': 'United States', 'CA': 'Canada', 'JP': 'Japan', 'TR': 'Türkiye',
             'SA': 'Saudi Arabia', 'AE': 'United Arab Emirates', 'NL': 'Netherlands',
             'AU': 'Australia', 'CH': 'Switzerland', 'IE': 'Ireland', 'SG': 'Singapore'}
ALIASES = {code: [name] for code, name in COUNTRIES.items()}
ALIASES['GB'] += ['England and Wales', 'England & Wales', 'Scotland', 'Northern Ireland', 'UK']
ALIASES['US'] += ['United States of America', 'USA', 'Delaware', 'Washington State', 'State of Washington']
ALIASES['TR'] += ['Turkey', 'Turkiye']
ALIASES['SA'] += ['Kingdom of Saudi Arabia']


def query_jurisdiction(query):
    found = []
    for code, names in ALIASES.items():
        for name in sorted(names, key=len, reverse=True):
            pattern = r'\b(?:incorporated\s+in|domiciled\s+in|country\s*:|jurisdiction\s*:)\s*' + re.escape(name) + r'\b'
            if re.search(pattern, query, re.I):
                found.append(code)
                query = re.sub(pattern, ' ', query, flags=re.I)
    return query, list(dict.fromkeys(found))


def extract_issuer_jurisdiction(pages, company):
    candidates = []
    for number, page in enumerate(pages, 1):
        text = re.sub(r'\s+', ' ', page)
        for code, names in ALIASES.items():
            for name in names:
                pattern = r'\b(?:incorporated|domiciled|organized|organised)\s+(?:(?:and\s+(?:incorporated|domiciled)|under\s+the\s+laws\s+of)\s+)?(?:in\s+)?(?:the\s+)?' + re.escape(name) + r'\b'
                for match in re.finditer(pattern, text, re.I):
                    prefix = text[max(0, match.start()-260):match.start()]
                    # The subject must explicitly be this issuer, not a list of subsidiaries.
                    sentence = re.split(r'[.;]', prefix)[-1]
                    if re.search(r'\b(subsidiar\w*|associate\w*|joint venture\w*)\b', sentence, re.I):
                        continue
                    if not identity_match(sentence, company):
                        continue
                    excerpt = (sentence + text[match.start():match.end()+70]).strip()
                    candidates.append({'country': code, 'country_name': COUNTRIES[code], 'physical_page': number,
                                       'meaning': 'issuer incorporation or domicile', 'excerpt': excerpt})
    codes = {row['country'] for row in candidates}
    if len(codes) == 1:
        return candidates[0]
    return {'country': None, 'meaning': 'issuer incorporation or domicile',
            'reason': 'No unambiguous issuer incorporation/domicile evidence was established.'}

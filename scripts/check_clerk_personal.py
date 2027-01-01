"""Read-only public Clerk preview organization requirement check."""
import argparse
import json
import re
from urllib.request import urlopen


def personal_accounts_enabled(environment):
    return environment.get('organization_settings', {}).get('force_organization_selection') is False


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('issuer')
    issuer = parser.parse_args().issuer
    if not re.fullmatch(r'https://[a-z0-9-]+\.clerk\.accounts\.dev', issuer):
        parser.error('Expected the preview Clerk development issuer')
    with urlopen(issuer + '/v1/environment', timeout=10) as response:
        allowed = personal_accounts_enabled(json.load(response))
    print('Personal account check:', 'passed' if allowed else 'blocked')
    raise SystemExit(0 if allowed else 1)

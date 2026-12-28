"""Sanitized local baseline and exact-value built-asset secret checks. No network."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform

from dotenv import dotenv_values

root = Path('.')
files = []
for directory in ('src', 'tests', 'scripts', 'supabase', 'web/src'):
    for file in Path(directory).rglob('*'):
        if file.is_file() and not any(p in {'node_modules', '__pycache__', 'test-results'} for p in file.parts):
            files.append(file)
files += [Path(name) for name in ('pyproject.toml', 'uv.lock', 'web/package.json', 'web/package-lock.json',
                                  'tests/db/package-lock.json', 'web/vite.config.ts', 'web/vite.acceptance.config.ts')]
manifest = {str(file).replace('\\', '/'): hashlib.sha256(file.read_bytes()).hexdigest() for file in sorted(set(files))}
environment = {}
secrets = []
for path in (Path('.env'), Path('web/.env')):
    values = dotenv_values(path) if path.exists() else {}
    environment[str(path)] = {name: bool(value) for name, value in values.items()}
    secrets.extend(value for name, value in values.items() if value and
                   any(part in name.upper() for part in ('SECRET', 'SERVICE_ROLE', 'EXA_API_KEY', 'GROQ_API_KEY')))
secrets.extend(value for name, value in os.environ.items() if value and
               any(part in name.upper() for part in ('SUPABASE_SECRET', 'SERVICE_ROLE', 'EXA_API_KEY', 'GROQ_API_KEY')))
assets = [p for p in Path('web/dist').rglob('*') if p.is_file()]
matches = sum(any(secret.encode() in p.read_bytes() for secret in secrets) for p in assets)
source_matches = sum(any(secret.encode() in p.read_bytes() for secret in secrets) for p in set(files))
locked_installs = {}
for directory in ('web', 'tests/db'):
    lock = json.loads((Path(directory) / 'package-lock.json').read_text())['packages']
    installed = json.loads((Path(directory) / 'node_modules/.package-lock.json').read_text())['packages']
    mismatches = [name for name, metadata in installed.items()
                  if name not in lock or metadata.get('version') != lock[name].get('version')]
    locked_installs[directory] = {'installed_entries': len(installed), 'version_mismatches': len(mismatches)}
result = {'python': platform.python_version(), 'platform': platform.system(),
          'versions': {name: importlib.metadata.version(name) for name in ('fastapi', 'uvicorn', 'pytest', 'ruff', 'pymupdf')},
          'environment_names_present': environment, 'source_sha256': manifest,
          'asset_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in assets},
          'built_asset_secret_check': {'assets': len(assets), 'nonempty_secret_values_compared': len(set(secrets)),
                                       'matching_asset_count': matches},
          'source_known_secret_check': {'files': len(set(files)), 'matching_file_count': source_matches,
                                        'not_a_general_secret_scanner': True},
          'installed_npm_lock_comparison': locked_installs,
          'hosted_isolation': 'Not established by credential presence; no hosted tests authorized from this inventory.'}
Path('.local/batch4-inventory.json').write_text(json.dumps(result, indent=2))
print(json.dumps({key: result[key] for key in ('python', 'platform', 'versions', 'built_asset_secret_check',
                                            'source_known_secret_check', 'installed_npm_lock_comparison', 'hosted_isolation')}))
if matches or source_matches or any(item['version_mismatches'] for item in locked_installs.values()):
    raise SystemExit(1)

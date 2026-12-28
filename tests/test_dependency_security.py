"""Offline regression gates for patched third-party parsing of hostile input."""
import json
import subprocess
import sys
import textwrap

import pytest

from bs4 import BeautifulSoup

from src.agent.state import Company
from src.tools.publisher_identity import publisher_identity


def bounded_probe(code):
    # A process timeout prevents a vulnerable dependency from hanging pytest.
    result = subprocess.run([sys.executable, '-c', textwrap.dedent(code)],
                            capture_output=True, text=True, timeout=10, check=True)
    metrics = json.loads(result.stdout)
    assert metrics['cpu_seconds'] < 1.0, metrics
    return metrics


def test_traceparent_malformed_and_oversized_are_bounded():
    bounded_probe('''
        import json, time
        from opentelemetry.trace import get_current_span
        from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
        parser = TraceContextTextMapPropagator()
        valid = '00-' + '1' * 32 + '-' + '2' * 16 + '-01'
        start = time.process_time()
        for value in (valid + ' ' * 100_000 + '\\n!', 'invalid', valid + '\\r\\ninvalid'):
            assert not get_current_span(parser.extract({'traceparent': value})).get_span_context().is_valid
        assert get_current_span(parser.extract({'traceparent': valid})).get_span_context().is_valid
        print(json.dumps({'cpu_seconds': time.process_time() - start}))
    ''')


def test_deep_html_descendant_selection_is_bounded():
    bounded_probe('''
        import json, time
        from bs4 import BeautifulSoup
        start = time.process_time()
        soup = BeautifulSoup('<div>' * 400 + '<a href="annual.pdf">Annual report</a>' + '</div>' * 400,
                             'html.parser')
        assert soup.select('section div div div') == []
        assert len(soup.select('div a[href]')) == 1
        print(json.dumps({'cpu_seconds': time.process_time() - start}))
    ''')


def test_publisher_selectors_ignore_template_claims_preserve_real_claims():
    template = '<template><meta property="og:site_name" content="Acme"></template>'
    navigation = '<link rel="canonical" href="https://issuer.example/"><a href="/investors">Investors</a>'
    company = Company(name='Acme')
    assert publisher_identity(BeautifulSoup(navigation + template, 'html.parser'),
                              'https://issuer.example/', company) is None
    actual = '<meta property="og:site_name" content="Acme">'
    result = publisher_identity(BeautifulSoup(navigation + template + actual, 'html.parser'),
                                'https://issuer.example/', company)
    assert result and result['name'] == 'Acme'


@pytest.mark.parametrize('soft_fallback', [False, True])
def test_embedding_cache_lock_excludes_second_process_and_releases(tmp_path, monkeypatch, soft_fallback):
    """Compatibility with HF's real wrapper, not proof of all upstream CVEs."""
    from huggingface_hub.utils import _fixes

    if soft_fallback:
        class UnsupportedNativeLock:
            def __init__(self, *args, **kwargs):
                pass

            def acquire(self, **kwargs):
                raise NotImplementedError('use SoftFileLock instead')

        monkeypatch.setattr(_fixes, 'FileLock', UnsupportedNativeLock)
    path = tmp_path / 'model-cache.lock'
    code = '''
import sys
from filelock import FileLock, SoftFileLock, Timeout
lock_type = SoftFileLock if sys.argv[2] == 'soft' else FileLock
try:
    with lock_type(sys.argv[1], timeout=0.2):
        print('acquired')
except Timeout:
    print('contended')
'''

    def contender():
        result = subprocess.run([sys.executable, '-c', code, str(path),
                                 'soft' if soft_fallback else 'native'],
                                capture_output=True, text=True, timeout=10, check=True)
        return result.stdout.strip()

    with pytest.raises(RuntimeError, match='fixture interruption'):
        with _fixes.WeakFileLock(path, timeout=1):
            assert contender() == 'contended'
            raise RuntimeError('fixture interruption')
    assert contender() == 'acquired'

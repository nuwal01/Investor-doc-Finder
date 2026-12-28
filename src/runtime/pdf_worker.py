"""Private one-document entry point. No network clients, server keys or shared writes."""
import json
import os
import sys
from pathlib import Path


def main():
    # Parent assigns process-tree isolation before authorizing any document work.
    if sys.stdin.buffer.read(1) != b'1':
        return 1
    directory = Path(sys.argv[1])
    payload = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
    limits = payload['limits']
    if os.name == 'posix':
        import resource
        memory = limits['parser_memory_mb'] * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (limits['parser_cpu_seconds'], limits['parser_cpu_seconds']))
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024 * 1024, 16 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    from types import SimpleNamespace
    from src.agent.state import Company, ReportRequest
    from src.tools import diagnostics
    from src.tools.errors import ProviderError, VerificationError
    from src.tools.verifier import PdfVerifier

    events = []
    token = diagnostics.bind(events)
    try:
        verifier = PdfVerifier(SimpleNamespace(settings=SimpleNamespace(**limits), fetch=None))
        evidence = verifier._verify_content((directory / 'document.pdf').read_bytes(),
            Company.model_validate(payload['company']), ReportRequest.model_validate(payload['request']),
            payload['link_context'])
        result = {'evidence': evidence}
    except VerificationError as exc:
        result = {'verification_error': str(exc)[:1000]}
    except (ProviderError, MemoryError):
        result = {'resource_error': True}
    except Exception:
        result = {'worker_error': True}
    finally:
        diagnostics.reset(token)
    result['timings'] = events[:10]
    encoded = json.dumps(result, ensure_ascii=False).encode('utf-8')
    if len(encoded) > 4 * 1024 * 1024:
        return 1
    (directory / 'result.json').write_bytes(encoded)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Single-process Render entry point; configuration/preflight runs in lifespan."""
import os

import uvicorn


def main():
    os.environ['ENVIRONMENT'] = 'production'
    raw_port = os.environ.get('PORT', '8000')
    if not (raw_port.isascii() and raw_port.isdigit() and len(raw_port) <= 5 and 1 <= int(raw_port) <= 65535):
        raise RuntimeError('Invalid service port')
    port = int(raw_port)
    # Process-local task state and quotas require exactly one worker/instance.
    uvicorn.run('src.api.app:app', host='0.0.0.0', port=port, workers=1,
                limit_concurrency=64, backlog=64, timeout_keep_alive=5,
                timeout_graceful_shutdown=20, proxy_headers=False, access_log=False)


if __name__ == '__main__':
    main()

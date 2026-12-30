# Candidate Linux runtime: build/run/scan acceptance remains mandatory.
# Release owner must resolve these version tags to reviewed immutable digests.
FROM node:24.16.0-bookworm-slim AS node
FROM ghcr.io/astral-sh/uv:0.11.23 AS uv
FROM python:3.12.13-slim-bookworm AS runtime
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=uv /uv /usr/local/bin/uv
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && apt-get update && apt-get install -y --no-install-recommends tini tesseract-ocr tesseract-ocr-eng ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/idf-browsers EMBEDDING_CACHE_DIR=/opt/idf-models \
    ENABLE_EMBEDDINGS=true ENVIRONMENT=production
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --extra embeddings
COPY web/package.json web/package-lock.json ./web/
RUN npm --prefix web ci --include=dev \
    && npm --prefix web exec -- playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
COPY src ./src
COPY scripts/render_official_page.mjs scripts/ocr_native.mjs scripts/ocr_windows.ps1 scripts/check_embeddings.py scripts/check_production_runtime.py scripts/start_production.py ./scripts/
# Provision public model/data at build time. No search may download them.
RUN uv run --no-sync python -m scripts.check_embeddings \
    && mkdir -p .local/ocr-data \
    && python -c "import hashlib,pathlib,urllib.request; p=pathlib.Path('.local/ocr-data/ara.traineddata.gz'); b=urllib.request.urlopen('https://cdn.jsdelivr.net/npm/@tesseract.js-data/ara@1.0.0/4.0.0_best_int/ara.traineddata.gz',timeout=60).read(8*1024*1024); assert hashlib.sha256(b).hexdigest()=='f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639'; p.write_bytes(b)" \
    && useradd --create-home --uid 10001 idf \
    && chown -R idf:idf /app/.local /opt/idf-models
USER idf
EXPOSE 8000
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/app/.venv/bin/python", "-m", "scripts.start_production"]

# Optional verification target uses the SAME base/runtime assets, no server secrets.
# Run checks in a container, not during image construction (browser sandbox differs).
FROM runtime AS verification
USER root
RUN uv sync --frozen --extra embeddings
COPY tests ./tests
COPY scripts/batch4_fixture_api.py scripts/check_batch4_load.py scripts/check_browser_startup_cohort.py scripts/check_linux_runtime.py scripts/run_linux_validation.sh ./scripts/
USER idf
ENV IDF_RUN_LIVE_TESTS=0 IDF_RUN_LIVE_AUTH=0 IDF_BROWSER_RUNTIME_TESTS=1
CMD ["/app/.venv/bin/python", "-m", "pytest", "-q", "-rs", "--tb=short", "-p", "no:cacheprovider"]

# Default build must never select the dev/test stage.
FROM runtime AS production

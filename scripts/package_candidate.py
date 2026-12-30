"""Assemble reviewable Docker and static-site inputs without Git or credentials.

This command only writes under .local/candidates. It never starts the application,
connects to a provider, runs a migration or publishes an artifact.
"""
import hashlib
import io
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FIXED = (
    ".dockerignore", ".python-version", "Dockerfile", "pyproject.toml", "uv.lock",
    "scripts/render_official_page.mjs", "scripts/ocr_native.mjs", "scripts/ocr_windows.ps1",
    "scripts/check_embeddings.py", "scripts/check_production_runtime.py", "scripts/start_production.py",
    "scripts/batch4_fixture_api.py", "scripts/check_batch4_load.py", "scripts/check_browser_startup_cohort.py",
    "scripts/check_linux_runtime.py", "scripts/check_linux_sandbox.py", "scripts/run_linux_validation.sh",
    "web/index.html", "web/package.json", "web/package-lock.json", "web/tsconfig.json", "web/vercel.json",
    "web/vite.config.ts", "web/vite.acceptance.config.ts", "web/vite.public.ts", "web/vite.render.config.ts",
    "web/vite.public.test.mjs", "web/playwright.config.ts", "web/fixture-server.test.mjs",
)


def inputs(root):
    names = set(FIXED)
    for directory, suffixes in (("src", {".py"}), ("tests", {".py"}),
                                ("web/src", {".ts", ".tsx", ".css"}), ("web/tests", {".ts"})):
        for folder, subfolders, files in (root / directory).walk():
            subfolders[:] = [d for d in subfolders if d not in {"__pycache__", "node_modules", "db"}
                             and not d.startswith(".") and not (folder / d).is_junction()]
            names.update((folder / f).relative_to(root).as_posix() for f in files
                         if not f.startswith(".") and Path(f).suffix in suffixes)
    if not {"src/api/main.py", "tests/test_api.py", "web/src/main.tsx"} <= names:
        raise ValueError("Incomplete candidate source tree")
    for name in sorted(names):
        path = root / name
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError("Unsafe source path or unexpected file size")
        # All allowlisted inputs are text. Canonical LF keeps the reviewed
        # archive identical across Windows checkouts and Linux CI.
        yield name, path.read_bytes().replace(b'\r\n', b'\n')


def candidate(root):
    files = dict(inputs(root))
    # Non-stage COPY sources must be present in the release and permitted in the context.
    ignore = files[".dockerignore"].decode().splitlines()
    if next(line for line in ignore if line and not line.startswith("#")) != "**":
        raise ValueError("Docker context must default to deny")
    docker = files["Dockerfile"].decode()
    for line in docker.splitlines():
        if not line.startswith("COPY ") or line.startswith("COPY --from="):
            continue
        for source in line.split()[1:-1]:
            if source in {"src", "tests"}:
                if f"!{source}/**/*.py" not in ignore:
                    raise ValueError("Python sources missing from Docker context")
            elif source not in files or f"!{source}" not in ignore:
                raise ValueError("Unexpected or missing Docker COPY input")
    if (not docker.rstrip().endswith("FROM runtime AS production")
            or 'CMD ["/app/.venv/bin/python", "-m", "scripts.start_production"]' not in docker
            or "USER idf" not in docker or "--uid 10001" not in docker):
        raise ValueError("Review production stage, entrypoint and runtime identity")
    web = json.loads(files["web/package.json"])
    lock = json.loads(files["web/package-lock.json"])["packages"][""]
    if not web["scripts"].get("build:render") or any(web[key] != lock[key] for key in ("dependencies", "devDependencies")):
        raise ValueError("Review static build command and lockfile")

    output = io.BytesIO()
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, data in files.items())
    files["SHA256SUMS"] = manifest.encode()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name)  # Stable timestamp, independent of local checkout times.
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() or archive.namelist() != list(files) or any(
                archive.read(name) != data for name, data in files.items()):
            raise ValueError("Candidate verification failed")
    return output.getvalue(), len(files) - 1


def main():
    content, count = candidate(ROOT)
    digest = hashlib.sha256(content).hexdigest()
    directory = ROOT / ".local/candidates"
    if directory.resolve() != directory:
        raise ValueError("Unsafe candidate destination")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"idf-2.1-{digest[:16]}.zip"
    if not target.exists():
        with target.open("xb") as output:
            output.write(content)
    if target.resolve() != target or target.read_bytes() != content:
        raise ValueError("Existing candidate differs")
    print(json.dumps({"archive": target.name, "sha256": digest, "inputs": count,
                      "bytes": len(content), "kind": "build inputs only"}))


if __name__ == "__main__":
    main()

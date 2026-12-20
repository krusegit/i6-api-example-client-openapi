"""Regenerate ``python/generated/<api>-client/`` from ``openapi/<api>.openapi.json``.

Runs the lockfile-pinned openapi-python-client once per API with
``tools/python/<api>.yaml`` and writes ``python/generated/<api>-client/``. Each output directory is deleted first, tool caches are
removed and line endings normalised to LF, so the output is byte-identical on
every run and OS. Generator warnings fail the run. Never edit the output.

Usage (from tools/python/): uv run generate.py
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

APIS = ("echo-alpha", "echo-beta")
TOOLS_DIR = Path(__file__).resolve().parent
REPO_DIR = TOOLS_DIR.parents[1]
PYTHON_DIR = REPO_DIR / "python"
OPENAPI_DIR = REPO_DIR / "openapi"


def main() -> int:
    # The generator runs `ruff` as a post-hook by name: use the pinned one.
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join(
        [str(Path(sys.executable).parent), env.get("PATH", "")]
    )
    for api in APIS:
        output = PYTHON_DIR / "generated" / f"{api}-client"
        shutil.rmtree(output, ignore_errors=True)
        command = [
            sys.executable, "-m", "openapi_python_client", "generate",
            "--path", str(OPENAPI_DIR / f"{api}.openapi.json"),
            "--config", str(TOOLS_DIR / f"{api}.yaml"),
            "--meta", "uv",
            "--output-path", str(output),
            "--fail-on-warning",
        ]  # fmt: skip
        result = subprocess.run(command, cwd=PYTHON_DIR, env=env, check=False)
        if result.returncode != 0:
            print(f"generate: {api}: generator failed", file=sys.stderr)
            return 1
        for cache in [*output.rglob(".ruff_cache"), *output.rglob("__pycache__")]:
            shutil.rmtree(cache, ignore_errors=True)
        files = sorted(p for p in output.rglob("*") if p.is_file())
        for path in files:
            data = path.read_bytes()
            if b"\r\n" in data:
                path.write_bytes(data.replace(b"\r\n", b"\n"))
        print(f"generate: {len(files)} files in {output}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

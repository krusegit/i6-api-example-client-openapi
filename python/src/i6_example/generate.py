"""``generate``: regenerate the committed client from the OpenAPI snapshot.

Runs the lockfile-pinned ``openapi-python-client`` against
``openapi/i6-api.openapi.json`` with ``openapi-python-client.yaml`` and writes a
standalone package project to ``python/generated/i6-api-client/``. The output
directory is deleted first, so files for removed schemas or operations never
linger, and line endings are normalised to LF so the result is byte-identical
on every OS. Never edit the generated files by hand; rerun this instead.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from i6_example.paths import GENERATED_DIR, GENERATOR_CONFIG, PYTHON_DIR, SPEC_PATH

# Tool caches the generator's ruff post-hooks leave behind; not part of the output.
_CACHE_DIRS = (".ruff_cache", "__pycache__")


def generator_command(*, fail_on_warning: bool) -> list[str]:
    """Return the generator invocation (run with the current interpreter)."""
    command = [
        sys.executable,
        "-m",
        "openapi_python_client",
        "generate",
        "--path",
        str(SPEC_PATH),
        "--config",
        str(GENERATOR_CONFIG),
        "--meta",
        "uv",
        "--output-path",
        str(GENERATED_DIR),
    ]
    if fail_on_warning:
        command.append("--fail-on-warning")
    return command


def _environment() -> dict[str, str]:
    """Put this interpreter's script directory first on PATH.

    The generator runs ``ruff`` as a post-hook by name; this makes it resolve to
    the lockfile-pinned ruff in the project environment on every OS.
    """
    env = dict(os.environ)
    scripts_dir = str(Path(sys.executable).parent)
    env["PATH"] = os.pathsep.join([scripts_dir, env.get("PATH", "")])
    return env


def _tidy_output(root: Path) -> int:
    """Drop tool caches and convert CRLF to LF; return the number of files kept."""
    for cache in [p for p in root.rglob("*") if p.is_dir() and p.name in _CACHE_DIRS]:
        shutil.rmtree(cache, ignore_errors=True)
    count = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        data = path.read_bytes()
        if b"\r\n" in data:
            path.write_bytes(data.replace(b"\r\n", b"\n"))
        count += 1
    return count


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="generate",
        description="Regenerate python/generated/i6-api-client from the OpenAPI snapshot.",
    )
    parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        help="treat generator warnings as errors",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for ``uv run generate``."""
    args = _parse_args(argv)
    if not SPEC_PATH.is_file():
        print(f"generate: {SPEC_PATH} not found; run `uv run fetch-spec` first", file=sys.stderr)
        return 1
    shutil.rmtree(GENERATED_DIR, ignore_errors=True)
    command = generator_command(fail_on_warning=args.fail_on_warning)
    completed = subprocess.run(command, cwd=PYTHON_DIR, env=_environment(), check=False)  # noqa: S603 - fixed argv, no shell
    if completed.returncode != 0:
        print(f"generate: generator exited with {completed.returncode}", file=sys.stderr)
        return completed.returncode
    count = _tidy_output(GENERATED_DIR)
    print(f"generate: {count} files in {GENERATED_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

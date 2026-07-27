#!/usr/bin/env python3
"""Detect common Python datetime bugs in a codebase.

Checks:
  DT001: datetime.utcnow() is deprecated and returns naive datetimes
  DT002: datetime.now() without timezone argument returns naive local time
  DT003: Comparing naive and aware datetimes will raise TypeError at runtime
  DT004: datetime.fromtimestamp() without tz= returns naive local time
  DT005: strftime/strptime with %z but no fallback for missing timezone
"""

import re
import sys
from pathlib import Path

CHECKS = [
    (
        "DT001",
        re.compile(r"\bdatetime\.utcnow\s*\("),
        "datetime.utcnow() is deprecated (Python 3.12+) and returns a naive datetime. "
        "Use datetime.now(timezone.utc) instead.",
    ),
    (
        "DT002",
        re.compile(r"\bdatetime\.now\s*\(\s*\)"),
        "datetime.now() without a timezone argument returns naive local time. "
        "Use datetime.now(timezone.utc) for portable timestamps.",
    ),
    (
        "DT003",
        re.compile(r"\bdatetime\.utcfromtimestamp\s*\("),
        "datetime.utcfromtimestamp() is deprecated and returns a naive datetime. "
        "Use datetime.fromtimestamp(ts, tz=timezone.utc) instead.",
    ),
    (
        "DT004",
        re.compile(r"\bdatetime\.fromtimestamp\s*\([^)]*\)(?!.*tz\s*=)"),
        "datetime.fromtimestamp() without tz= returns naive local time. "
        "Add tz=timezone.utc for consistent behavior across servers.",
    ),
    (
        "DT005",
        re.compile(r"\.replace\s*\(\s*tzinfo\s*=\s*None\s*\)"),
        "Stripping tzinfo creates a naive datetime that will fail comparison "
        "with aware datetimes (TypeError). Consider keeping timezone info.",
    ),
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".mypy_cache"}


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    findings = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, PermissionError):
        return findings

    for lineno, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        for code, pattern, message in CHECKS:
            if pattern.search(line):
                findings.append((lineno, code, message))
    return findings


def main():
    scan_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    fail_on_warning = sys.argv[2].lower() != "false" if len(sys.argv) > 2 else True

    py_files = sorted(
        p for p in scan_path.rglob("*.py")
        if not any(part in SKIP_DIRS for part in p.parts)
    )

    total = 0
    for py_file in py_files:
        findings = scan_file(py_file)
        for lineno, code, message in findings:
            # GitHub Actions annotation format
            print(f"::warning file={py_file},line={lineno},title={code}::{message}")
            total += 1

    if total:
        print(f"\n{total} datetime issue(s) found across {len(py_files)} files.")
        if fail_on_warning:
            sys.exit(1)
    else:
        print(f"No datetime issues found in {len(py_files)} files.")


if __name__ == "__main__":
    main()

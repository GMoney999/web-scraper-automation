#!/usr/bin/env python3
"""Static validation for the scraper_vm role.

Checks, without contacting any remote host:
1. Every template referenced via `src:` in role tasks exists in the
   role's templates/ directory.
2. Every `scraper*` variable used in Jinja expressions (tasks, handlers,
   defaults values, templates) is defined as a key in the role defaults.
3. Every `scraper*` key in inventory group_vars overrides a key that is
   defined in the role defaults (single variable namespace).

Exit code 0 on success, 1 with a list of findings on failure.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / "roles" / "scraper_vm"
GROUP_VARS = ROOT / "inventories" / "sandbox" / "group_vars" / "scraper.yml"

KEY_RE = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*):")
SRC_RE = re.compile(r"^\s*src:\s*[\"']?([\w.\-/]+)[\"']?\s*$")
JINJA_RE = re.compile(r"{{(.*?)}}|{%(.*?)%}", re.DOTALL)
SCRAPER_TOKEN_RE = re.compile(r"\bscraper[a-zA-Z0-9_]*\b")


def top_level_keys(path: Path) -> set:
    keys = set()
    if not path.exists():
        return keys
    for line in path.read_text().splitlines():
        match = KEY_RE.match(line)
        if match:
            keys.add(match.group(1))
    return keys


def jinja_tokens(text: str) -> set:
    tokens = set()
    for match in JINJA_RE.finditer(text):
        expr = match.group(1) or match.group(2) or ""
        tokens.update(SCRAPER_TOKEN_RE.findall(expr))
    return tokens


def main() -> int:
    errors = []

    tasks_file = ROLE / "tasks" / "main.yml"
    handlers_file = ROLE / "handlers" / "main.yml"
    defaults_file = ROLE / "defaults" / "main.yml"
    templates_dir = ROLE / "templates"

    # 1. Template references in tasks must resolve to real files.
    for idx, line in enumerate(tasks_file.read_text().splitlines(), start=1):
        match = SRC_RE.match(line)
        if match and not (templates_dir / match.group(1)).exists():
            errors.append(
                f"tasks/main.yml:{idx} references missing template {match.group(1)!r}"
            )

    # 2. Every scraper* variable used must be defined in role defaults.
    defined = top_level_keys(defaults_file)
    sources = [tasks_file, defaults_file]
    if handlers_file.exists():
        sources.append(handlers_file)
    sources.extend(sorted(templates_dir.glob("*.j2")))
    for path in sources:
        used = jinja_tokens(path.read_text())
        for token in sorted(used - defined):
            errors.append(
                f"{path.relative_to(ROOT)} uses {token!r}, "
                "which is not defined in role defaults"
            )

    # 3. Inventory overrides must match role defaults (one namespace).
    for key in sorted(top_level_keys(GROUP_VARS)):
        if key.startswith("scraper") and key not in defined:
            errors.append(
                f"{GROUP_VARS.relative_to(ROOT)} sets {key!r}, "
                "which has no matching role default"
            )

    if errors:
        print("FAIL: scraper_vm role validation")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("PASS: scraper_vm role validation")
    return 0


if __name__ == "__main__":
    sys.exit(main())

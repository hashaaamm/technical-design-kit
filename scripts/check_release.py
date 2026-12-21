"""Checks to run before a release of the technical design kit.

Usage:  python3 -I scripts/check_release.py [--bmad-validator PATH]

1. Every skills/*/SKILL.md starts with front matter whose values strict YAML parsers read as
   written: a plain (unquoted) value may not hold ": " or " #", or start with a character YAML
   gives a meaning to. `npx skills add` uses a strict parser and silently skips a skill that fails.
2. Every skills/*/template.html passes its own check_design.py.
3. With --bmad-validator, BMAD's own validate_manifests.py (from a BMAD install:
   .claude/skills/bmad/scripts/validate_manifests.py) checks the module record and the bmod.toml
   files. It needs uv: `uv run --no-cache <validator> --project-root .` is what is run.

Standard library only. Exit status: 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECIAL_START = tuple("!&*|>%@`{[,?-#'\"")


def front_matter_problems(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return [f"{path}: no front matter at the top"]
    problems = []
    for n, line in enumerate(m.group(1).split("\n"), 2):
        km = re.match(r"([A-Za-z0-9_-]+):(?: (.*))?$", line)
        if not km:
            if line.strip() and not line.startswith((" ", "\t")):
                problems.append(f"{path}:{n}: not a `key: value` line")
            continue
        value = (km.group(2) or "").strip()
        if not value or value[0] in "\"'" or value in ("|", ">", "|-", ">-"):
            continue
        if ": " in value or " #" in value or value.startswith(SPECIAL_START):
            problems.append(f"{path}:{n}: `{km.group(1)}` is unquoted and holds a character strict YAML "
                            "reads differently; put the value in double quotes")
    return problems


def main(argv: list[str]) -> int:
    validator = None
    if argv[:1] == ["--bmad-validator"] and len(argv) == 2:
        validator = Path(argv[1])
    elif argv:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    failed = False
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    for skill in skills:
        for p in front_matter_problems(skill):
            print(f"FAIL {p}")
            failed = True
    print(f"front matter: {len(skills)} skills read")
    for template in sorted((ROOT / "skills").glob("design-*/template.html")):
        checker = template.parent / "check_design.py"
        run = subprocess.run([sys.executable, "-I", str(checker), str(template)], capture_output=True, text=True)
        print(f"{'ok  ' if run.returncode == 0 else 'FAIL'} {template.parent.name}: its checker on its template")
        failed |= run.returncode != 0
    if validator is not None:
        run = subprocess.run(["uv", "run", "--no-cache", str(validator), "--project-root", str(ROOT)],
                             capture_output=True, text=True)
        out = (run.stdout.strip() or run.stderr.strip()).splitlines()
        print(("ok   " if run.returncode == 0 else "FAIL ") + "BMAD validator: " + (out[-1] if out else "no output"))
        if run.returncode != 0:
            print("\n".join(out))
        failed |= run.returncode != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

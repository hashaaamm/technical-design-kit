"""Checks to run before a release of the technical design kit.

Usage:  python3 -I scripts/check_release.py [--smoke] [--bmad-validator PATH]

1. Every skills/*/SKILL.md starts with front matter whose values strict YAML parsers read as
   written: a plain (unquoted) value may not hold ": " or " #", or start with a character YAML
   gives a meaning to. `npx skills add` uses a strict parser and silently skips a skill that fails.
2. Every skill answers to `help`: a help.md beside its SKILL.md with the kit's headings in their
   order, the `help` instruction in SKILL.md, and `help` first in its argument-hint if it has one.
3. Every skills/*/template.html passes its own check_design.py.
4. With --bmad-validator, BMAD's own validate_manifests.py (from a BMAD install:
   .claude/skills/bmad/scripts/validate_manifests.py) checks the module record and the bmod.toml
   files. It needs uv: `uv run --no-cache <validator> --project-root .` is what is run.
5. With --smoke, the kit end to end on the seven template designs, in a temporary folder: the
   hub is built, verified with no error, briefed in full and compact form, and every design's own
   brief is written; a design whose kind points outside the kit runs nothing.

Standard library only. Exit status: 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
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
            problems.append(
                f"{path}:{n}: `{km.group(1)}` is unquoted and holds a character strict YAML "
                "reads differently; put the value in double quotes"
            )
    return problems


HELP_PARTS = (
    "# Help: {name}\n",
    "\n**What it does.** ",
    "\n**Use it when** ",
    "\n## How to call it\n",
    "\n## Which ",
    "\n## What you get\n",
    "\n## What it never does\n",
    "\n## Needs\n",
)
HELP_LINE = "**`help`** (also `--help` or `-h`): show the person [`help.md`](help.md) as it stands"


def help_problems(skill: Path) -> list[str]:
    """What stops a skill from answering to `help`; `skill` is its SKILL.md."""
    problems = []
    text = skill.read_text(encoding="utf-8")
    if HELP_LINE not in text:
        problems.append(f"{skill}: no `help` instruction that shows help.md")
    hint = re.search(r'^argument-hint: "?(.*)$', text, re.M)
    if hint and not hint.group(1).startswith("help | "):
        problems.append(f"{skill}: `argument-hint` does not start with `help | `")
    page = skill.parent / "help.md"
    if not page.is_file():
        return [*problems, f"{page}: missing"]
    body, at = page.read_text(encoding="utf-8"), 0
    for part in HELP_PARTS:
        part = part.format(name=skill.parent.name)
        found = body.find(part, at) if at else (0 if body.startswith(part) else -1)
        if found < 0:
            problems.append(f"{page}: `{part.strip()}` is missing or out of order")
            break
        at = found + len(part)
    return problems


def run_kit(*args: str) -> subprocess.CompletedProcess:
    script = ROOT / "skills" / "technical-design-kit" / args[0]
    return subprocess.run([sys.executable, "-I", str(script), *args[1:]], capture_output=True, text=True)


def smoke() -> list[str]:
    """The kit on the template designs; the problems found."""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for template in sorted((ROOT / "skills").glob("design-*/template.html")):
            shutil.copy(template, folder / f"{template.parent.name[len('design-') :]}.html")
        hub, brief = folder / "index.html", folder / "kit-design-brief.md"
        steps = [
            ("build the hub", run_kit("build_kit.py", "build", str(hub), str(folder))),
            ("verify the kit", run_kit("verify_kit.py", str(folder))),
            ("full brief", run_kit("brief_kit.py", str(hub), "-o", str(folder / "full.md"))),
            ("compact brief", run_kit("brief_kit.py", str(hub), "--compact", "-o", str(brief))),
        ]
        for name, run in steps:
            if run.returncode != 0:
                problems.append(f"{name}: exit {run.returncode}: {(run.stdout + run.stderr).strip()[-400:]}")
        designs = len(list((ROOT / "skills").glob("design-*/template.html")))
        written = len(list(folder.glob("*-brief.md"))) - 1  # less the kit brief itself
        if written != designs:
            problems.append(f"compact brief: {written} design briefs written, expected {designs}")
        # A design whose kind climbs out of the kit must run nothing.
        marker = folder / "outside" / "RAN"
        (folder / "outside").mkdir()
        for script in ("check_design.py", "brief.py"):
            (folder / "outside" / script).write_text(f"open({str(marker)!r}, 'w').write('ran')\n")
        text = (folder / "database.html").read_text(encoding="utf-8")
        climb = "database/" + "../" * 12 + str(folder / "outside").lstrip("/")
        (folder / "bad").mkdir()
        (folder / "bad" / "bad.html").write_text(text.replace('"kind": "database"', f'"kind": "{climb}"', 1))
        run_kit("verify_kit.py", str(folder / "bad"))
        run_kit("brief_kit.py", str(folder / "bad"), "-o", str(folder / "bad" / "b.md"))
        if marker.exists():
            problems.append("a design whose kind points outside the kit ran a script there")
    return problems


def main(argv: list[str]) -> int:
    validator, do_smoke = None, False
    args = list(argv)
    if "--smoke" in args:
        do_smoke = True
        args.remove("--smoke")
    if args[:1] == ["--bmad-validator"] and len(args) == 2:
        validator = Path(args[1])
    elif args:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    failed = False
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    for skill in skills:
        for p in front_matter_problems(skill):
            print(f"FAIL {p}")
            failed = True
    print(f"front matter: {len(skills)} skills read")
    for skill in skills:
        for p in help_problems(skill):
            print(f"FAIL {p}")
            failed = True
    print(f"help: {len(skills)} skills read")
    for template in sorted((ROOT / "skills").glob("design-*/template.html")):
        checker = template.parent / "check_design.py"
        run = subprocess.run([sys.executable, "-I", str(checker), str(template)], capture_output=True, text=True)
        print(f"{'ok  ' if run.returncode == 0 else 'FAIL'} {template.parent.name}: its checker on its template")
        failed |= run.returncode != 0
    if do_smoke:
        problems = smoke()
        for p in problems:
            print(f"FAIL kit smoke test: {p}")
        print(
            "ok   kit smoke test: hub, verify, full and compact briefs, outside kind runs nothing"
            if not problems
            else ""
        )
        failed |= bool(problems)
    if validator is not None:
        run = subprocess.run(
            ["uv", "run", "--no-cache", str(validator), "--project-root", str(ROOT)], capture_output=True, text=True
        )
        out = (run.stdout.strip() or run.stderr.strip()).splitlines()
        print(("ok   " if run.returncode == 0 else "FAIL ") + "BMAD validator: " + (out[-1] if out else "no output"))
        if run.returncode != 0:
            print("\n".join(out))
        failed |= run.returncode != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

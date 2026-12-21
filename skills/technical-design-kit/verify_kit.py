#!/usr/bin/env python3
"""Verify a technical design kit before it is handed over.

Usage: python3 -I verify_kit.py <design file> [...]   (or a folder of designs)

A hub among them (a file whose design-data says `meta.kind` is `kit`) is left out, whatever its
file name.

Builds on build_kit.py's reading and cross-referencing, and adds what a hub build does not
stop for. It prints findings and exits 1 when any is an error:

  error  a link lands on nothing (shows the nearest names the target kind does own)
  error  anything the design's own checker (its skill's check_design.py) calls an error
  warn   anything that checker warns about: for an architecture, a part that names a
         technology and shows the neutral glyph (a cloud or tool logo is missing)
  warn   a name owned twice by designs of one kind
  warn   a design page that does not speak the kit contract
  warn   a design with no `meta.kind`

It fetches nothing and edits nothing: icons are fetched by the design skill (its "Icons" step),
links are fixed in the design that is wrong, by its own skill.
"""
from __future__ import annotations

import difflib
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_kit as bk  # noqa: E402

def member_check(d: dict) -> list[tuple[str, str]]:
    """Run the design's own checker (its skill's check_design.py) and return its errors and warnings."""
    checker = Path(__file__).resolve().parent.parent / f"design-{d['kind']}" / "check_design.py"
    if not checker.is_file():
        return [("note", f"no checker found for a `{d['kind']}` design ({checker.parent.name}/check_design.py)")]
    run = subprocess.run([sys.executable, "-I", str(checker), str(d["path"])], capture_output=True, text=True)
    out = []
    for line in run.stdout.splitlines():
        m = re.match(r"\s*(ERROR|error|WARN|warn)\s+(.*)", line)
        if m:
            out.append(("error" if m.group(1).lower() == "error" else "warn", "its own checker: " + m.group(2)))
    if run.returncode and not any(lvl == "error" for lvl, _ in out):
        out.append(("error", f"its own checker failed (exit {run.returncode})"))
    return out


def main(argv: list[str]) -> int:
    paths: list[Path] = []
    for a in argv:
        p = Path(a)
        paths += sorted(p.glob("*.html")) if p.is_dir() else [p]
    paths = [p for p in paths if not bk.is_hub(p)]  # a hub is told by its content, not its name
    if not paths:
        print(__doc__.strip().split("\n\n")[0])
        return 2
    loaded = bk.load(paths)
    if loaded is None:
        return 1
    designs, names, findings = loaded
    owners: dict[str, set[str]] = {}
    for kind, name in bk.owners_by_kind_name(designs, names):
        owners.setdefault(kind, set()).add(name)
    rows: list[tuple[str, str, str]] = []
    for f in findings:
        text = f["text"]
        if f["level"] == "error" and "which no " in text and " design of this kit has" in text:
            kind = text.split("which no ")[1].split(" design")[0]
            target = text.split("links to `")[1].split("`")[0]
            near = difflib.get_close_matches(target, sorted(owners.get(kind, ())), n=3, cutoff=0.4)
            if near:
                text += "; nearest: " + ", ".join(f"`{x}`" for x in near)
        rows.append((f["level"], f["design"], text))
    for d in designs:
        if d["kind"] == "other":
            rows.append(("warn", d["id"], "no `meta.kind`: the hub cannot cross-reference it"))
        if d["kind"] != "other":
            rows += [(lvl, d["id"], text) for lvl, text in member_check(d)]
    order = {"error": 0, "warn": 1, "note": 2}
    rows.sort(key=lambda r: order.get(r[0], 3))
    for lvl, design, text in rows:
        print(f"{lvl:5} {design}: {text}")
    errors = sum(1 for r in rows if r[0] == "error")
    warns = sum(1 for r in rows if r[0] == "warn")
    print(f"{len(designs)} designs; {errors} errors, {warns} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

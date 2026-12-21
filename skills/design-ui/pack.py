"""Pack a design-ui design: a working folder in, the one design HTML file out, and back.

Usage:  python3 -I <this skill's folder>/pack.py init DIR
        python3 -I <this skill's folder>/pack.py build DIR OUT.html
        python3 -I <this skill's folder>/pack.py unpack DESIGN.html DIR

The design HTML file is the single source of truth. The folder is working material, so that
markup is written as markup and never hand-escaped inside JSON; `unpack` regenerates it from the
file at any time, and `build` then `unpack` then `build` gives the same file, byte for byte.

  init    scaffold DIR (new or empty) from the template's worked example, ready to be replaced
  build   make OUT.html from this skill's template.html and DIR, then run check_design.py on it
  unpack  split DESIGN.html into DIR (new or empty), to revise it

The folder:

  design.json                        everything except markup, CSS and font bytes
  build.html                         the build section: Decided, Open questions, Document updates
  shared.css                         CSS every screen shares (the JSON's top-level css)
  screens/<screen id>/<state id>.html   a state's markup
  screens/<screen id>/<state id>.css    a state's own CSS (optional)
  screens/<screen id>/screen.css     the screen's CSS (optional)
  components/<component id>/<example id>.html   a component example's markup
  components/<component id>/<example id>.css    its CSS (optional)
  fonts/<file>                       a font file; in design.json the font says "file": "fonts/<file>"
                                     where the design file says "data": "data:font/...;base64,...",
                                     and so does each entry of a font's "files" (one per weight)

Standard library only. Exit status: 0 on success, 1 on any error, 2 on wrong usage.
"""

from __future__ import annotations

import base64
import html
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the checker is loaded from this folder; leave no cache in it
HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template.html"
OPEN = '<script type="application/json" id="design-data">'
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
FONT_TYPES = {"woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "otf": "font/otf"}
EXT_OF = {v: k for k, v in FONT_TYPES.items()}


class PackError(Exception):
    pass


# ---------- The file: its three filled parts ----------


def split_page(text: str, where: str) -> tuple[list[str], int, int, int, int]:
    """Return (lines, json start, json end, build start, build end) as line indexes (exclusive bounds)."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if line.strip() == OPEN]
    if len(starts) != 1:
        raise PackError(f"{where}: {len(starts)} lines are exactly {OPEN}; there must be one")
    j0 = starts[0] + 1
    j1 = next((i for i in range(j0, len(lines)) if lines[i].strip() == "</script>"), None)
    if j1 is None:
        raise PackError(f"{where}: the design-data block has no closing </script> line")
    body = next((i for i, line in enumerate(lines) if line.strip().startswith("<body")), None)
    if body is None:
        raise PackError(f"{where}: no <body> line")
    bstarts = [i for i in range(body, len(lines)) if lines[i].strip().startswith('<section class="build"')]
    if len(bstarts) != 1:
        raise PackError(f'{where}: {len(bstarts)} lines start with <section class="build"; there must be one')
    b0 = bstarts[0] + 1
    b1 = next((i for i in range(b0, len(lines)) if lines[i].strip() == "</section>"), None)
    if b1 is None:
        raise PackError(f"{where}: the build section has no closing </section> line")
    return lines, j0, j1, b0, b1


def dump_json(data: dict) -> str:
    """The JSON block as the design file holds it: one space indent, and never '</'."""
    return json.dumps(data, indent=1, ensure_ascii=False).replace("</", "<\\/")


# ---------- Small file helpers ----------


def read(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def body_of(path: Path) -> str:
    """A markup or CSS file's text, without the one newline the folder adds at its end."""
    text = read(path)
    return text[:-1] if text.endswith("\n") else text


def safe_id(value: object, what: str) -> str:
    if not isinstance(value, str) or not ID.match(value):
        raise PackError(
            f"{what} {value!r} cannot name a file: use letters, digits, - _ . (and start with a letter or digit)"
        )
    return value


def with_key(obj: dict, old: str, new: str, value: object) -> dict:
    """The same object with key old replaced by key new, in the same place."""
    return {(new if k == old else k): (value if k == old else v) for k, v in obj.items()}


def face_slug(x: dict, i: int) -> str:
    """What names one file of a font: its weight ("100 900" gives 100-900) and its style when not normal."""
    weight = re.sub(r"[^0-9]+", "-", str(x.get("weight", ""))).strip("-") or f"file{i + 1}"
    style = re.sub(r"[^a-z]+", "", str(x.get("style", "")).lower())
    return weight + (f"-{style}" if style and style != "normal" else "")


def empty_dir(d: Path) -> None:
    if d.exists() and (not d.is_dir() or any(d.iterdir())):
        raise PackError(f"{d} exists and is not an empty folder: give a new or empty one")


# ---------- unpack: file -> folder ----------


def unpack_text(text: str, where: str, out: Path) -> list[str]:
    lines, j0, j1, b0, b1 = split_page(text, where)
    try:
        data = json.loads("\n".join(lines[j0:j1]))
    except json.JSONDecodeError as exc:
        raise PackError(f"{where}: the design-data JSON does not parse: {exc}") from exc
    if not isinstance(data, dict):
        raise PackError(f"{where}: the design-data JSON is not an object")
    files: dict[Path, str | bytes] = {}

    def take(obj: dict, key: str, path: str) -> None:
        if isinstance(obj.get(key), str):
            files[Path(path)] = obj.pop(key) + "\n"

    take(data, "css", "shared.css")
    for s in data.get("screens") or []:
        if not isinstance(s, dict):
            continue
        sid = safe_id(s.get("id"), "a screen id")
        take(s, "css", f"screens/{sid}/screen.css")
        for st in s.get("states") or []:
            if isinstance(st, dict):
                stid = safe_id(st.get("id"), f"a state id of screen {sid}")
                take(st, "html", f"screens/{sid}/{stid}.html")
                take(st, "css", f"screens/{sid}/{stid}.css")
    for c in data.get("components") or []:
        if not isinstance(c, dict):
            continue
        for x in c.get("examples") or []:
            if isinstance(x, dict):
                cid = safe_id(c.get("id"), "a component id")
                xid = safe_id(x.get("id"), f"an example id of component {cid}")
                take(x, "html", f"components/{cid}/{xid}.html")
                take(x, "css", f"components/{cid}/{xid}.css")
    for d in data.get("directions") or []:
        if not isinstance(d, dict) or not isinstance(d.get("fonts"), dict):
            continue
        for role, f in list(d["fonts"].items()):
            if not isinstance(f, dict):
                continue
            stem = f"fonts/{safe_id(d.get('id'), 'a direction id')}-{safe_id(role, 'a font role')}"

            def font_out(obj: dict, name: str, role: str = role, d: dict = d) -> dict:
                """obj with its data written as a file of fonts/ and named by "file"; unchanged when it embeds none."""
                data = obj.get("data")
                m = re.match(r"^data:([^;,]+);base64,(.*)$", data, re.S) if isinstance(data, str) else None
                if not m or m.group(1) not in EXT_OF:
                    return obj
                name = f"{name}.{EXT_OF[m.group(1)]}"
                if Path(name) in files:
                    raise PackError(
                        f"{where}: two files of the {role} font of direction {d.get('id')} have the same weight and "
                        "style"
                    )
                try:
                    files[Path(name)] = base64.b64decode(m.group(2), validate=True)
                except ValueError as exc:
                    raise PackError(f"{where}: the {role} font of direction {d.get('id')} is not valid base64") from exc
                return with_key(obj, "data", "file", name)

            # One file per weight: fonts/<direction>-<role>-<weight>[-<style>].<ext>; the single file keeps its name
            if isinstance(f.get("files"), list):
                f["files"] = [
                    font_out(x, f"{stem}-{face_slug(x, i)}") if isinstance(x, dict) else x
                    for i, x in enumerate(f["files"])
                ]
            d["fonts"][role] = font_out(f, stem)
    files[Path("build.html")] = "\n".join(lines[b0:b1]) + "\n"
    files[Path("design.json")] = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    empty_dir(out)
    for rel, content in files.items():
        if isinstance(content, bytes):
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            (out / rel).write_bytes(content)
        else:
            write(out / rel, content)
    return sorted(str(p) for p in files)


# ---------- build: folder -> file ----------


def build_text(folder: Path, template: str) -> tuple[str, list[str]]:
    notes: list[str] = []
    if not folder.is_dir():
        raise PackError(f"{folder} is not a folder")
    dj = folder / "design.json"
    if not dj.is_file():
        raise PackError(f"{dj} is missing: the folder needs design.json (pack.py init makes one)")
    try:
        data = json.loads(read(dj))
    except json.JSONDecodeError as exc:
        raise PackError(f"{dj}: does not parse as JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise PackError(f"{dj}: must hold a JSON object")
    used: set[Path] = {Path("design.json"), Path("build.html")}
    problems: list[str] = []

    def put(obj: dict, key: str, rel: str, required: bool, what: str) -> None:
        p = folder / rel
        if p.is_file():
            if key in obj:
                problems.append(f'{what}: both {rel} and a "{key}" in design.json; keep one')
                return
            obj[key] = body_of(p)
            used.add(Path(rel))
        elif required and key not in obj:
            problems.append(f"{rel} is missing: {what}")

    sh = folder / "shared.css"
    if sh.is_file():
        if "css" in data:
            problems.append('shared.css and a top-level "css" in design.json; keep one')
        else:
            data["css"] = body_of(sh)
            used.add(Path("shared.css"))
    for i, s in enumerate(data.get("screens") or []):
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not ID.match(s["id"]):
            problems.append(f"screens[{i}] needs an id of letters, digits, - _ .")
            continue
        sid = s["id"]
        states = s.pop("states", None)
        put(s, "css", f"screens/{sid}/screen.css", False, f"the CSS of screen {sid}")
        if states is not None:
            s["states"] = states
        for j, st in enumerate(states or []):
            if not isinstance(st, dict) or not isinstance(st.get("id"), str) or not ID.match(st["id"]):
                problems.append(f"screen {sid}, state {j + 1} needs an id of letters, digits, - _ .")
                continue
            put(st, "html", f"screens/{sid}/{st['id']}.html", True, f"the markup of state {st['id']} of screen {sid}")
            put(st, "css", f"screens/{sid}/{st['id']}.css", False, "")
    for i, c in enumerate(data.get("components") or []):
        if not isinstance(c, dict):
            continue
        for j, x in enumerate(c.get("examples") or []):
            if (
                not isinstance(c.get("id"), str)
                or not ID.match(c["id"])
                or not isinstance(x, dict)
                or not isinstance(x.get("id"), str)
                or not ID.match(x["id"])
            ):
                problems.append(
                    f"components[{i}] example {j + 1}: the component and the example each need an id of letters, "
                    "digits, - _ ."
                )
                continue
            put(
                x,
                "html",
                f"components/{c['id']}/{x['id']}.html",
                True,
                f"the markup of example {x['id']} of component {c['id']}",
            )
            put(x, "css", f"components/{c['id']}/{x['id']}.css", False, "")
    for d in data.get("directions") or []:
        if not isinstance(d, dict) or not isinstance(d.get("fonts"), dict):
            continue
        for role, f in list(d["fonts"].items()):
            if not isinstance(f, dict):
                continue

            def font_in(obj: dict, what: str) -> dict:
                """obj with the font file its "file" names embedded as "data"; unchanged when it names none."""
                if "file" not in obj:
                    return obj
                rel = obj["file"]
                ext = str(rel).rsplit(".", 1)[-1].lower()
                p = folder / str(rel)
                if "data" in obj:
                    problems.append(f"{what}: both file and data; keep one")
                elif ext not in FONT_TYPES:
                    problems.append(f"{what}: {rel} is not a .woff2, .woff, .ttf or .otf file")
                elif not p.is_file() or p.resolve().parent != (folder / "fonts").resolve():
                    problems.append(f"{what}: {rel} is not a file in fonts/")
                else:
                    used.add(Path(rel))
                    uri = f"data:{FONT_TYPES[ext]};base64," + base64.b64encode(p.read_bytes()).decode("ascii")
                    return with_key(obj, "file", "data", uri)
                return obj

            what = f"direction {d.get('id')}, font {role}"
            if isinstance(f.get("files"), list):
                f["files"] = [
                    font_in(x, f"{what}, file {i + 1}") if isinstance(x, dict) else x for i, x in enumerate(f["files"])
                ]
            d["fonts"][role] = font_in(f, what)
    bh = folder / "build.html"
    if not bh.is_file():
        problems.append("build.html is missing: the build section (Decided, Open questions, Document updates)")
    if problems:
        raise PackError("the folder is not complete:\n  - " + "\n  - ".join(problems))
    build = body_of(bh)
    if re.search(r"</?section\b", build, re.I) or "<script" in build.lower():
        raise PackError("build.html holds a <section> or a <script>: it is only the inside of the build section")
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder)
        if p.is_file() and rel not in used and not rel.name.startswith("."):
            notes.append(f"not used: {rel} (no screen, state, example or font names it)")

    lines, j0, j1, b0, b1 = split_page(template, "template.html")
    # Replace the later region first, so the earlier one's line numbers still hold
    regions = sorted([(j0, j1, [dump_json(data)]), (b0, b1, build.split("\n"))], reverse=True)
    if regions[0][0] < regions[1][1]:
        raise PackError("template.html: the design-data block and the build section overlap")
    for start, end, new in regions:
        lines = lines[:start] + new + lines[end:]
    text = "\n".join(lines)
    title = data.get("meta", {}).get("title") if isinstance(data.get("meta"), dict) else None
    if isinstance(title, str) and title:
        text = re.sub(
            r"<title>.*?</title>",
            lambda _: "<title>" + html.escape(title, quote=False) + "</title>",
            text,
            count=1,
            flags=re.S,
        )
    return text, notes


def run_checker(path: Path) -> bool:
    spec = importlib.util.spec_from_file_location("check_design", HERE / "check_design.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.check_file(path)


# ---------- The commands ----------


def cmd_init(folder: Path) -> int:
    files = unpack_text(read(TEMPLATE), "template.html", folder)
    print(f"made {folder} from the template's example ({len(files)} files)")
    print("Everything in it is the example (Parcel desk): replace all of it, then")
    print(f"  python3 -I {HERE / 'pack.py'} build {folder} <name>-ui-design.html")
    return 0


def cmd_build(folder: Path, out: Path) -> int:
    if out.exists():
        try:
            split_page(read(out), str(out))
        except PackError as err:
            raise PackError(f"{out} exists and is not a design file: choose another path") from err
    text, notes = build_text(folder, read(TEMPLATE))
    write(out, text)
    for n in notes:
        print(f"  note  {n}")
    print(f"wrote {out}")
    return 0 if run_checker(out) else 1


def cmd_unpack(design: Path, folder: Path) -> int:
    if not design.is_file():
        raise PackError(f"{design} is not a file")
    files = unpack_text(read(design), str(design), folder)
    print(f"unpacked {design} into {folder} ({len(files)} files)")
    return 0


def main(argv: list[str]) -> int:
    usage = __doc__.strip().split("\n\n")[1]
    try:
        if len(argv) == 2 and argv[0] == "init":
            return cmd_init(Path(argv[1]))
        if len(argv) == 3 and argv[0] == "build":
            return cmd_build(Path(argv[1]), Path(argv[2]))
        if len(argv) == 3 and argv[0] == "unpack":
            return cmd_unpack(Path(argv[1]), Path(argv[2]))
    except PackError as exc:
        print(f"ERROR {exc}")
        return 1
    print(usage)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

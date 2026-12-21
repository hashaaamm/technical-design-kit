"""Build a technical design kit: one hub page over a set of design files.

Usage:
  python3 -I <this skill's folder>/build_kit.py build HUB.html [--title T] [--lede L] [--bundle] \
DESIGN.html|FOLDER [...]
  python3 -I <this skill's folder>/build_kit.py refresh HUB.html
  python3 -I <this skill's folder>/build_kit.py check DESIGN.html [...]

build    writes HUB.html from hub.html (beside this script) and the design files, in the order
         given. A folder stands for every design file in it, architecture first. A kit may hold
         several files of one kind (many request flows, many flowcharts): the hub groups them.
         The hub frames each design, so the designs stay where they are and stay the sources.
         With --bundle the designs are carried inside the hub: a copy to send, not a source.
refresh  rebuilds an existing hub from the design files it already lists, keeping its title,
         lede and order. Run it after any design changes.
check    reads the designs and prints the findings across them, writing nothing.

The hub is derived: it is the only file this script writes, and nobody edits it by hand. Standard
library only. From each design it reads the design-data JSON block (kind, title, status, the
names the design owns, the links it declares to other designs) and the plain-HTML cards (open
questions, differences found). Across designs it reports a link that lands on nothing, a link to
a kind of design the kit does not hold, and a name two designs of one kind both own.

Exit status: 0 when the hub was written or the check ran with no error finding; 1 when a file
could not be read, or when a finding is an error (a link lands on nothing, a link is malformed).
build and refresh still write the hub on an error finding, so the hub lists it; warnings and
notes never fail.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

OPEN = '<script type="application/json" id="design-data">'
# A design file names its own kind (meta.kind), and the kit runs that kind's scripts. The kind is
# read from a file the kit did not write, so it must be a plain name and the script must sit in a
# design skill folder beside this one: never a path the file chooses.
KIND_NAME = re.compile(r"^[a-z][a-z0-9-]{0,40}$")


def member_script(kind: object, script: str) -> Path | None:
    """The `script` of the design skill for `kind` (design-<kind>/<script> beside this skill), or None."""
    if not isinstance(kind, str) or not KIND_NAME.match(kind) or script not in ("check_design.py", "brief.py"):
        return None
    skills = Path(__file__).resolve().parent.parent
    path = (skills / f"design-{kind}" / script).resolve()
    if path.parent.parent != skills or path.parent.name != f"design-{kind}" or not path.is_file():
        return None
    return path


KIND_LABELS = {
    "architecture": "Architecture",
    "database": "Database",
    "langgraph": "Agent graph",
    "request-flow": "Request flows",
    "flowchart": "Flowcharts",
    "ui": "Screens",
    "release-pipeline": "Release pipeline",
    "other": "Design",
}


def extract_json(text: str) -> tuple[dict | None, str | None]:
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if line.strip() == OPEN]
    if len(starts) != 1:
        return None, f"{len(starts)} design-data blocks; there must be one"
    for end in range(starts[0] + 1, len(lines)):
        if lines[end].strip() == "</script>":
            try:
                data = json.loads("\n".join(lines[starts[0] + 1 : end]))
            except json.JSONDecodeError as exc:
                return None, f"the design-data JSON does not parse: {exc}"
            return (data, None) if isinstance(data, dict) else (None, "the design-data JSON is not an object")
    return None, "the design-data block has no closing </script> line"


class Cards(HTMLParser):
    """The plain-HTML cards of a design: each card's heading and the rows of its tables and lists."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict] = []
        self.card: dict | None = None
        self.depth = 0
        self.grab: str | None = None
        self.buf: list[str] = []
        self.row: list[str] | None = None
        self.in_head = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        cls = dict(attrs).get("class") or ""
        if tag == "article" and "bcard" in cls.split():
            self.card = {"title": "", "rows": []}
            self.depth = 0
        if self.card is None:
            return
        if tag == "article":
            self.depth += 1
        elif tag == "h3":
            self.grab, self.buf = "h3", []
        elif tag == "thead":
            self.in_head = True
        elif tag == "tr" and not self.in_head:
            self.row = []
        elif tag in ("td", "li") and (self.row is not None or tag == "li"):
            self.grab, self.buf = tag, []
        elif tag == "code" and self.grab:
            self.buf.append("`")

    def handle_endtag(self, tag: str) -> None:
        if self.card is None:
            return
        if tag == "code" and self.grab:
            self.buf.append("`")
        elif tag == "h3" and self.grab == "h3":
            self.card["title"] = clean("".join(self.buf))
            self.grab = None
        elif tag == "td" and self.grab == "td" and self.row is not None:
            self.row.append(clean("".join(self.buf)))
            self.grab = None
        elif tag == "li" and self.grab == "li":
            self.card["rows"].append([clean("".join(self.buf))])
            self.grab = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.card["rows"].append(self.row)
            self.row = None
        elif tag == "thead":
            self.in_head = False
        elif tag == "article":
            self.depth -= 1
            if self.depth <= 0:
                self.cards.append(self.card)
                self.card = None

    def handle_data(self, data: str) -> None:
        if self.grab:
            self.buf.append(data)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def read_cards(text: str) -> dict[str, list[list[str]]]:
    parser = Cards()
    parser.feed(text)
    out: dict[str, list[list[str]]] = {"open": [], "differences": []}
    for card in parser.cards:
        title = card["title"].lower()
        if "open question" in title:
            out["open"] += card["rows"]
        elif "differences found" in title or "difference found" in title:
            out["differences"] += card["rows"]
    return out


# ---------- What each kind of design owns, what can be selected in it, and its numbers ----------
# An extractor returns (owned, items, numbers):
#   owned    [(type, name, select id)]        the names this design is the source of
#   items    [(select id, label, object)]     what a reader can select; links and mentions are found in these
#   numbers  [(count, label)]                 the design in numbers, for its card
# A design whose kind has no extractor is framed and listed, with no cross-reference.


def count(n: int, one: str, many: str) -> tuple[str, str]:
    return str(n), one if n == 1 else many


def ex_database(d: dict):
    owned, items = [], []
    ents = d.get("entities") or {}
    for key, e in ents.items():
        if not isinstance(e, dict):
            continue
        name = e.get("name") or key
        outside = e.get("kind") == "external"
        owned.append(("store outside the database" if outside else e.get("kind", "table"), name, key))
        items.append((key, name, e))
    for i, r in enumerate(d.get("relations") or []):
        if isinstance(r, dict):
            items.append((f"rel:{r.get('id') or 'r' + str(i + 1)}", f"{r.get('from')} → {r.get('to')}", r))
    stored = [e for e in ents.values() if isinstance(e, dict) and e.get("kind") != "external"]
    numbers = [
        count(len(stored), "table", "tables"),
        count(len(d.get("relations") or []), "relation", "relations"),
        count(sum(len(e.get("fields") or []) for e in stored), "field", "fields"),
        count(sum(len(e.get("indexes") or []) for e in stored), "index", "indexes"),
    ]
    return owned, items, numbers


def ex_langgraph(d: dict):
    owned, items, seen = [], [], set()
    its = {k: v for k, v in (d.get("items") or {}).items() if isinstance(v, dict)}
    n_nodes = 0

    def own(key: str, it: dict, select: str) -> None:
        seen.add(key)
        owned.append(("agent" if it.get("agent") else "node", it.get("title") or key, select))
        for t in it.get("tools") or []:
            if isinstance(t, dict) and (t.get("name") or t.get("id")):
                owned.append(("tool", t.get("name") or t["id"], select))

    for v in d.get("views") or []:
        if not isinstance(v, dict):
            continue
        for nd in v.get("nodes") or []:
            if not isinstance(nd, dict):
                continue
            n_nodes += 1
            key = nd.get("item") or nd.get("id")  # a node finds its item by `item`, else by its own id
            it = its.get(key)
            if it is None:
                continue
            select = f"{v.get('id')}|{nd.get('id')}"
            items.append((select, it.get("title") or key, it))
            if key not in seen:
                own(key, it, select)
    for key, it in its.items():  # an agent on no view still has its inside view; it owns its names there
        if key not in seen and it.get("agent"):
            items.append((f"agent:{key}", it.get("title") or key, it))
            own(key, it, f"agent:{key}")
    tools = [
        t for it in its.values() for t in it.get("tools") or [] if isinstance(t, dict)
    ]  # a node's tools as well as an agent's
    numbers = [
        count(len(d.get("views") or []), "view", "views"),
        count(n_nodes, "node", "nodes"),
        count(sum(1 for i in its.values() if i.get("agent")), "agent", "agents"),
        count(len(tools), "tool", "tools"),
        count(len(d.get("flows") or []), "flow", "flows"),
    ]
    return owned, items, numbers


def named(obj: dict, *keys: str) -> str | None:
    for k in keys:
        if isinstance(obj.get(k), str) and obj[k]:
            return obj[k]
    return None


def dicts(d: dict, key: str) -> list[tuple[str, dict]]:
    """A set written as { id: element }, or as a list of elements that carry their id."""
    v = d.get(key)
    if isinstance(v, dict):
        return [(k, e) for k, e in v.items() if isinstance(e, dict)]
    if isinstance(v, list):
        return [(str(e.get("id", i + 1)), e) for i, e in enumerate(v) if isinstance(e, dict)]
    return []


def ex_architecture(d: dict):
    owned, items = [], []
    nodes = dicts(d, "nodes")
    for key, n in nodes:
        name = named(n, "code", "name") or key
        owned.append((n.get("kind") or "part", name, key))
        if (
            named(n, "name") and n["name"] != name
        ):  # a part answers to the name on its box as well as to its name in the code
            owned.append((n.get("kind") or "part", n["name"], key))
        items.append((key, named(n, "name", "code") or key, n))
    for key, b in dicts(d, "boundaries"):
        label = named(b, "label", "name") or key
        owned.append(("boundary", label, f"b:{key}"))
        items.append((f"b:{key}", label, b))
    for i, e in enumerate(d.get("edges") or []):
        if isinstance(e, dict):
            items.append((f"e:{e.get('id') or 'c' + str(i + 1)}", f"{e.get('from')} → {e.get('to')}", e))
    parts = [n for _, n in nodes if n.get("kind") not in ("person", "external")]
    numbers = [
        count(len(parts), "part", "parts"),
        count(sum(1 for n in parts if n.get("kind") in ("database", "storage", "cache")), "data store", "data stores"),
        count(len(d.get("edges") or []), "connection", "connections"),
        count(len(dicts(d, "boundaries")), "boundary", "boundaries"),
        count(len(d.get("flows") or []), "flow", "flows"),
    ]
    return owned, items, numbers


def ex_request_flow(d: dict):
    owned, items = [], []
    for key, p in dicts(d, "participants"):
        items.append((f"participant:{key}", named(p, "name", "title", "label") or key, p))
    n_messages = n_failures = 0
    scenarios = dicts(d, "scenarios")
    for sid, sc in scenarios:
        title = named(sc, "title", "name") or sid
        owned.append(("scenario", title, f"scenario:{sid}"))
        items.append((f"scenario:{sid}", title, {k: v for k, v in sc.items() if k != "steps"}))
        steps = [s for s in sc.get("steps") or [] if isinstance(s, dict)]
        if sc.get("kind") == "failure" or any(s.get("error") or s.get("lost") for s in steps):
            n_failures += 1
        number = 0
        for s in steps:
            if "from" not in s or "to" not in s:
                continue
            number += 1
            n_messages += 1
            items.append((f"{sid}::{s.get('id') or number}", f"{title} · {named(s, 'label') or number}", s))
    numbers = [
        count(len(dicts(d, "participants")), "participant", "participants"),
        count(len(scenarios), "scenario", "scenarios"),
        count(n_messages, "message", "messages"),
        count(n_failures, "failure path", "failure paths"),
    ]
    return owned, items, numbers


def ex_flowchart(d: dict):
    owned, items = [], []
    actors = {key: named(a, "name", "label") for key, a in dicts(d, "actors")}
    kinds = {"step": 0, "decision": 0, "end": 0}
    processes = dicts(d, "processes")
    for pid, p in processes:
        title = named(p, "name", "title", "label") or pid
        owned.append(("process", title, pid))
        items.append((pid, title, {k: v for k, v in p.items() if k not in ("nodes", "edges")}))
        for n in p.get("nodes") or []:
            if not isinstance(n, dict):
                continue
            kind = n.get("kind") or "step"
            kinds["step" if kind in ("step", "wait", "sub") else kind] = (
                kinds.get("step" if kind in ("step", "wait", "sub") else kind, 0) + 1
            )
            select = f"{pid}::{n.get('id')}"
            label = named(n, "title", "name") or str(n.get("id"))
            if named(n, "name"):
                owned.append((kind, n["name"], select))
            items.append((select, f"{title} · {label}", {**n, "doneBy": actors.get(n.get("actor"))}))
    numbers = [
        count(len(processes), "process", "processes"),
        count(kinds["step"], "step", "steps"),
        count(kinds["decision"], "decision", "decisions"),
        count(kinds["end"], "end", "ends"),
    ]
    return owned, items, numbers


def ex_release_pipeline(d: dict):
    owned, items = [], []
    sets = (
        ("pipelines", "pipeline"),
        ("jobs", "job"),
        ("gates", "gate"),
        ("artifacts", "artifact"),
        ("environments", "environment"),
        ("events", "trigger"),
        ("identities", "identity"),
        ("branches", "branch"),
    )
    for key, type_ in sets:
        for eid, e in dicts(d, key):
            name = named(e, "code", "name", "title") or eid
            if type_ != "branch":
                owned.append((type_, name, eid))
            items.append((eid, named(e, "name", "title", "code") or eid, e))
    for eid, e in dicts(d, "manual"):
        owned.append(("step by hand", named(e, "title", "name") or eid, eid))
        items.append((eid, named(e, "title", "name") or eid, e))
    numbers = [
        count(len(dicts(d, "pipelines")), "pipeline", "pipelines"),
        count(len(dicts(d, "jobs")), "job", "jobs"),
        count(len(dicts(d, "gates")), "gate", "gates"),
        count(len(dicts(d, "environments")), "environment", "environments"),
        count(len(dicts(d, "manual")), "step by hand", "steps by hand"),
    ]
    return owned, items, numbers


def ex_ui(d: dict):
    owned, items = [], []
    for key, s in dicts(d, "screens"):
        name = named(s, "name", "id") or key
        select = f"screen:{s.get('id') or key}"
        owned.append(("screen", name, select))
        items.append((select, named(s, "title", "name") or name, {k: v for k, v in s.items() if k != "states"}))
    for key, p in dicts(d, "principles"):
        items.append(
            (f"principle:{p.get('id') or key}", f"{p.get('id') or key} · {named(p, 'title', 'statement') or ''}", p)
        )
    for key, x in dicts(d, "directions"):
        items.append(
            (
                f"direction:{x.get('id') or key}",
                named(x, "name") or key,
                {k: v for k, v in x.items() if k not in ("light", "dark")},
            )
        )
    for key, c in dicts(d, "components"):
        items.append(
            (
                f"component:{c.get('id') or key}",
                named(c, "name") or key,
                {k: v for k, v in c.items() if k != "examples"},
            )
        )
    screens = dicts(d, "screens")
    numbers = [
        count(len(screens), "screen", "screens"),
        count(sum(len(s.get("states") or []) for _, s in screens), "state", "states"),
        count(len(dicts(d, "directions")), "direction", "directions"),
        count(len(dicts(d, "principles")), "principle", "principles"),
    ]
    return owned, items, numbers


EXTRACTORS = {
    "architecture": ex_architecture,
    "database": ex_database,
    "langgraph": ex_langgraph,
    "request-flow": ex_request_flow,
    "flowchart": ex_flowchart,
    "release-pipeline": ex_release_pipeline,
    "ui": ex_ui,
}


def read_design(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    data, problem = extract_json(text)
    title_tag = re.search(r"<title>(.*?)</title>", text, re.S)
    meta = (data or {}).get("meta") if isinstance((data or {}).get("meta"), dict) else {}
    kind = meta.get("kind") if isinstance(meta.get("kind"), str) else "other"
    design = {
        "path": path,
        "text": text,
        "kind": kind,
        "kindLabel": KIND_LABELS.get(kind, kind.replace("-", " ").capitalize()),
        "title": meta.get("title") or (clean(title_tag.group(1)) if title_tag else path.stem),
        "lede": meta.get("lede") or "",
        "status": meta.get("status") if isinstance(meta.get("status"), dict) else None,
        "cards": read_cards(text),
        "owned": [],
        "items": [],
        "numbers": [],
        "notes": [],
    }
    if problem:
        design["notes"].append(("warn", f"its data could not be read ({problem}); it is framed as it is"))
    elif kind == "other":
        design["notes"].append(
            (
                "note",
                "it does not say what kind of design it is (`meta.kind`), so it is framed as it is, with no "
                "cross-reference",
            )
        )
    elif kind not in EXTRACTORS:
        design["notes"].append(
            ("note", f"the kit has no reader for a `{kind}` design yet, so it is framed with no cross-reference")
        )
    else:
        design["owned"], design["items"], design["numbers"] = EXTRACTORS[kind](data)
    if "design-kit-page" not in text:
        design["notes"].append(
            ("note", "its page does not speak the kit contract: the hub cannot select a thing in it or set its theme")
        )
    return design


def owners_by_kind_name(designs: list[dict], names: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """The owned names by (kind of the owning design, name): a link `{kind, name}` lands on these."""
    kind_of = {d["id"]: d["kind"] for d in designs}
    out: dict[tuple[str, str], list[dict]] = {}
    for n in names:
        out.setdefault((kind_of[n["design"]], n["name"]), []).append(n)
    return out


def owned_twice(designs: list[dict], names: list[dict]) -> dict[tuple[str, str], list[str]]:
    """A name two designs of one kind both own, with those designs' ids in the kit's order.

    The one rule for "owned twice": the builder's finding and the brief's table both use it. The
    same name in designs of two kinds (an architecture's part and the agent graph's box for it) is
    one thing seen from two designs, not a name owned twice.
    """
    order = {d["id"]: i for i, d in enumerate(designs)}
    out = {}
    for key, owners in owners_by_kind_name(designs, names).items():
        ids = sorted({o["design"] for o in owners}, key=order.get)
        if len(ids) > 1:
            out[key] = ids
    return out


def shared_names(designs: list[dict], names: list[dict]) -> list[dict]:
    """The names more than one design uses, one row per thing, for a reader.

    A thing a design owns under two names (an architecture part's name in the code and the name
    on its box: the same select id and type) is one row, and so is a name several designs own (the
    same string). Each row: `names` (the first one the owner's), `owner` (the first name owned, in
    the kit's order), `owners` (every owning name), `also` (the other designs that use or own it,
    in the kit's order) and `twice` (the (kind, name) pairs `owned_twice` reports).
    """
    order = {d["id"]: i for i, d in enumerate(designs)}
    parent = list(range(len(names)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first: dict[tuple, int] = {}
    for i, n in enumerate(names):
        for key in (("name", n["name"]), ("select", n["design"], n["select"], n["type"])):
            if key in first:
                parent[find(i)] = find(first[key])
            else:
                first[key] = i
    groups: dict[int, list[dict]] = {}
    for i, n in enumerate(names):
        groups.setdefault(find(i), []).append(n)
    twice = owned_twice(designs, names)
    kind_of = {d["id"]: d["kind"] for d in designs}
    rows = []
    for members in groups.values():
        members.sort(key=lambda n: order[n["design"]])
        owner = members[0]
        strings = list(dict.fromkeys(n["name"] for n in members if n["design"] == owner["design"]))
        strings += [s for s in dict.fromkeys(n["name"] for n in members) if s not in strings]
        used = {n["design"] for n in members} | {a["design"] for n in members for a in n["also"]}
        if len(used) < 2:
            continue
        rows.append(
            {
                "names": strings,
                "owner": owner,
                "owners": members,
                "also": sorted(used - {owner["design"]}, key=order.get),
                "twice": sorted({(kind_of[n["design"]], n["name"]) for n in members} & set(twice)),
            }
        )
    rows.sort(key=lambda r: names.index(r["owner"]))
    return rows


def cross_reference(designs: list[dict]) -> tuple[list[dict], list[dict]]:
    names: list[dict] = []
    findings: list[dict] = []
    kinds = {d["kind"] for d in designs}
    for d in designs:
        for level, text in d["notes"]:
            findings.append({"level": level, "design": d["id"], "text": text})
        for type_, name, select in d["owned"]:
            names.append({"name": name, "type": type_, "design": d["id"], "select": select, "also": []})
    by_kind_name = owners_by_kind_name(designs, names)
    for (kind, name), ids in owned_twice(designs, names).items():
        findings.append(
            {
                "level": "warn",
                "design": ids[1],
                "text": f"`{name}` is owned by two {kind} designs of this kit: which one is the source?",
            }
        )
    # Links a design declares, then mentions: an owned name written in backticks, or as a whole value, elsewhere.
    for d in designs:
        for select, label, obj in d["items"]:
            for link in obj.get("links") or []:
                if (
                    not isinstance(link, dict)
                    or not isinstance(link.get("kind"), str)
                    or not isinstance(link.get("name"), str)
                ):
                    findings.append(
                        {
                            "level": "error",
                            "design": d["id"],
                            "select": select,
                            "text": f"`{label}` has a link that is not `{{kind, name}}`",
                        }
                    )
                    continue
                if link["kind"] not in kinds:
                    findings.append(
                        {
                            "level": "warn",
                            "design": d["id"],
                            "select": select,
                            "text": f"`{label}` links to `{link['name']}` in a {link['kind']} design, "
                            "and this kit holds none",
                        }
                    )
                    continue
                owners = by_kind_name.get((link["kind"], link["name"]), [])
                if not owners:
                    findings.append(
                        {
                            "level": "error",
                            "design": d["id"],
                            "select": select,
                            "text": f"`{label}` links to `{link['name']}`, "
                            f"which no {link['kind']} design of this kit has",
                        }
                    )
                for o in owners:
                    o["also"].append({"design": d["id"], "select": select, "label": label, "how": "link"})
            blob = json.dumps(obj, ensure_ascii=False)
            for n in names:
                if n["design"] == d["id"] or len(n["name"]) < 3:
                    continue
                if any(a["design"] == d["id"] and a["select"] == select for a in n["also"]):
                    continue
                if f"`{n['name']}`" in blob or f'"{n["name"]}"' in blob:
                    n["also"].append({"design": d["id"], "select": select, "label": label, "how": "mention"})
    order = {"error": 0, "warn": 1, "note": 2}
    findings.sort(key=lambda f: order.get(f["level"], 3))
    return names, findings


def slug(text: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "design"
    out, i = base, 2
    while out in taken:
        out, i = f"{base}-{i}", i + 1
    taken.add(out)
    return out


def load(paths: list[Path]) -> tuple[list[dict], list[dict], list[dict]] | None:
    designs, taken = [], set()
    for p in paths:
        if not p.is_file():
            print(f"ERROR {p}: no such file")
            return None
        d = read_design(p)
        d["id"] = slug(p.stem, taken)
        designs.append(d)
    names, findings = cross_reference(designs)
    return designs, names, findings


def report(designs: list[dict], names: list[dict], findings: list[dict]) -> int:
    """Print the kit in numbers and the findings; the exit status they call for."""
    for d in designs:
        nums = ", ".join(f"{n} {label}" for n, label in d["numbers"]) or "not read"
        print(f"  {d['kindLabel']:<17} {d['path']}  ({nums}; {len(d['cards']['open'])} open questions)")
    shared = sum(1 for n in names if n["also"])
    print(
        f"  {len(names)} names owned, {shared} used in more than one design, {sum(len(n['also']) for n in names)} "
        "cross-references"
    )
    for f in findings:
        print(f"  {f['level']:<5} {f['design']}: {f['text']}")
    if not findings:
        print("  ok    every link between designs lands, and no name is owned twice")
    return 1 if any(f["level"] == "error" for f in findings) else 0


def write_hub(
    hub: Path, designs: list[dict], names: list[dict], findings: list[dict], title: str, lede: str, bundle: bool
) -> None:
    template = (Path(__file__).parent / "hub.html").read_text(encoding="utf-8")
    hub_dir = hub.parent.resolve()
    listed = []
    for d in designs:
        short = (
            KIND_LABELS.get(d["kind"])
            if d["kind"] != "other" and sum(1 for x in designs if x["kind"] == d["kind"]) == 1
            else d["title"]
        )
        listed.append(
            {
                "id": d["id"],
                "kind": d["kind"],
                "kindLabel": d["kindLabel"],
                "title": d["title"],
                "short": short,
                "lede": d["lede"],
                "status": d["status"],
                "file": Path(os.path.relpath(d["path"].resolve(), hub_dir)).as_posix(),
                "numbers": d["numbers"],
                "cards": d["cards"],
                "inline": bundle,
            }
        )
    data = {
        "meta": {
            "kind": "kit",
            "title": title,
            "lede": lede,
            "eyebrow": "Technical design kit · a copy to send" if bundle else "Technical design kit",
            "built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "foot": "A copy that carries its designs inside it: the design files are the sources."
            if bundle
            else "Derived from the design files beside it, which are the sources. "
            "Rebuild it after any of them changes; never edit it.",
        },
        "designs": listed,
        "names": names,
        "findings": findings,
    }
    body = json.dumps(data, indent=1, ensure_ascii=False).replace("</", "<\\/")
    a = template.index("\n" + OPEN + "\n") + len(OPEN) + 2  # the block itself, not the comment that names it
    b = template.index("\n</script>", a)
    html = template[:a] + body + template[b:]
    docs = ""
    if bundle:
        for d in designs:
            encoded = base64.b64encode(d["text"].encode("utf-8")).decode("ascii")
            docs += f'<script type="text/plain" id="doc-{d["id"]}">{encoded}</script>\n'
    html = html.replace("<!--DOCS-->\n", docs)
    html = html.replace(
        "<title>Technical Design Kit</title>", "<title>" + title.replace("&", "&amp;").replace("<", "&lt;") + "</title>"
    )
    hub.write_text(html, encoding="utf-8")


ORDER = ["architecture", "database", "langgraph", "request-flow", "flowchart", "release-pipeline"]


def is_hub(path: Path) -> bool:
    """A hub, told by its content (its design-data says `meta.kind` is `kit`), never by its file name."""
    try:
        data, problem = extract_json(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False
    return not problem and isinstance(data.get("meta"), dict) and data["meta"].get("kind") == "kit"


def folder(directory: Path, hub: Path) -> list[Path]:
    """Every design file in a folder, in the kit's order of kinds, then by name; hubs are left out."""
    found = []
    for p in sorted(directory.glob("*.html")):
        if p.resolve() == hub.resolve():
            continue
        data, problem = extract_json(p.read_text(encoding="utf-8"))
        if problem:
            continue
        kind = (data.get("meta") or {}).get("kind") if isinstance(data.get("meta"), dict) else None
        if kind == "kit":
            continue
        found.append((ORDER.index(kind) if kind in ORDER else len(ORDER), p.name, p))
    return [p for _, _, p in sorted(found)]


def existing(hub: Path) -> dict | None:
    if not hub.is_file():
        print(f"ERROR {hub}: no such file")
        return None
    data, problem = extract_json(hub.read_text(encoding="utf-8"))
    if problem or (data.get("meta") or {}).get("kind") != "kit":
        print(f"ERROR {hub}: not a technical design kit hub ({problem or 'meta.kind is not kit'})")
        return None
    return data


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("build", "refresh", "check"):
        print(__doc__.strip().split("\n\n")[1])
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "check":
        loaded = load([Path(a) for a in rest])
        if loaded is None or not rest:
            return 1
        return report(*loaded)
    if not rest:
        print("ERROR name the hub file")
        return 1
    hub, rest = Path(rest[0]), rest[1:]
    title, lede, bundle = "Technical design kit", "", False
    if cmd == "refresh":
        old = existing(hub)
        if old is None:
            return 1
        if any(d.get("inline") for d in old.get("designs", [])):
            print(f"ERROR {hub} is a bundled copy: rebuild the hub it was copied from, then bundle again")
            return 1
        title, lede = old["meta"].get("title", title), old["meta"].get("lede", lede)
        paths = [hub.parent / d["file"] for d in old.get("designs", [])]
    else:
        paths = []
        while rest:
            a = rest.pop(0)
            if a == "--title" and rest:
                title = rest.pop(0)
            elif a == "--lede" and rest:
                lede = rest.pop(0)
            elif a == "--bundle":
                bundle = True
            elif Path(a).is_dir():
                paths += folder(Path(a), hub)
            else:
                paths.append(Path(a))
        if not paths:
            print("ERROR name at least one design file")
            return 1
        if hub.resolve() in {p.resolve() for p in paths}:
            print("ERROR the hub cannot be one of its own designs")
            return 1
    loaded = load(paths)
    if loaded is None:
        return 1
    write_hub(hub, *loaded, title=title, lede=lede, bundle=bundle)
    print(f"{hub}")
    return report(*loaded)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

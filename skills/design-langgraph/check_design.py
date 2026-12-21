"""Check a design-langgraph design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (views, nodes, edges, items, tools, flows, sources)
  and that every id it names exists;
- checks the page loads nothing from the network.

A design file written before this skill's schema (no "views" key) is reported as a legacy schema:
only the JSON parse and the network check are run.

Exit status: 0 when every file passes (warnings allowed), 1 when any file has an error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OPEN = '<script type="application/json" id="design-data">'
KIT_KIND = "langgraph"
KINDS = {"plain", "agent", "llm", "py", "tool", "io", "prompt", "exit", "svc", "human"}
EDGE_KINDS = {None, "", "cond", "exit"}
SIDES = {"t", "b", "l", "r"}
NETWORK = re.compile(
    r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|@import|url\(\s*["']?(?:https?:)?//|\bfetch\(|XMLHttpRequest""",
    re.IGNORECASE,
)


def extract(text: str) -> tuple[str | None, str | None]:
    """Return (json text, error) for the design-data block."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if line.strip() == OPEN]
    if not starts:
        return None, f"no line that is exactly {OPEN}"
    if len(starts) > 1:
        return None, f"{len(starts)} design-data blocks; there must be one"
    start = starts[0]
    for end in range(start + 1, len(lines)):
        if lines[end].strip() == "</script>":
            return "\n".join(lines[start + 1 : end]), None
    return None, "the design-data block has no closing </script> line"


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


def is_str_list(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def check_sources(r: Report, where: str, sources: object, docs: dict) -> None:
    if sources is None:
        return
    if not isinstance(sources, list):
        r.err(where, "sources must be a list")
        return
    for i, s in enumerate(sources):
        if not isinstance(s, dict) or not {"doc", "where", "says"} <= set(s):
            r.err(where, f"source {i + 1} needs doc, where and says")
        elif s["doc"] not in docs:
            r.err(where, f"source {i + 1} names doc {s['doc']!r}, which is not in docs")


def check_links(r: Report, where: str, links: object) -> None:
    """Links to other designs of a kit: each names a kind of design and a name that design owns."""
    if links is None:
        return
    if not isinstance(links, list):
        r.err(where, "links must be a list")
        return
    for i, link in enumerate(links):
        if not isinstance(link, dict) or not isinstance(link.get("kind"), str) or not isinstance(link.get("name"), str):
            r.err(where, f"link {i + 1} needs kind and name")


def check_item(r: Report, key: str, it: object, items: dict, docs: dict) -> None:
    where = f"items.{key}"
    if not isinstance(it, dict):
        r.err(where, "must be an object")
        return
    if not isinstance(it.get("title"), str):
        r.err(where, "needs a title")
    if "kind" in it and it["kind"] not in KINDS:
        r.err(where, f"kind {it['kind']!r} is not one of {sorted(KINDS)}")
    for f in ("in", "out", "list", "refs"):
        if f in it and not is_str_list(it[f]):
            r.err(where, f"{f} must be a list of strings")
    if "facts" in it and not (isinstance(it["facts"], dict) and all(isinstance(v, str) for v in it["facts"].values())):
        r.err(where, "facts must be an object of strings")
    if "prompt" in it:
        p = it["prompt"]
        if (
            not isinstance(p, dict)
            or not isinstance(p.get("role"), str)
            or not is_str_list(p.get("must"))
            or not is_str_list(p.get("not"))
        ):
            r.err(where, "prompt needs role (string), must and not (lists of strings)")
        else:
            check_sources(r, where + ".prompt", p.get("sources"), docs)
    if "table" in it:
        t = it["table"]
        if not isinstance(t, dict) or not is_str_list(t.get("head")) or not isinstance(t.get("rows"), list):
            r.err(where, "table needs head (list of strings) and rows (list of lists)")
        else:
            for i, row in enumerate(t["rows"]):
                if not is_str_list(row) or len(row) != len(t["head"]):
                    r.err(where, f"table row {i + 1} must be {len(t['head'])} strings, like head")
    if "runs" in it and not (isinstance(it["runs"], dict) and is_str_list(it["runs"].get("items", []))):
        r.err(where, "runs needs items (a list of strings), and may have code and note")
    if "tools" in it:
        if not isinstance(it["tools"], list):
            r.err(where, "tools must be a list")
        else:
            seen: set[str] = set()
            for i, t in enumerate(it["tools"]):
                tw = f"{where}.tools[{i}]"
                if not isinstance(t, dict) or not isinstance(t.get("id"), str) or not isinstance(t.get("name"), str):
                    r.err(tw, "a tool needs id and name")
                    continue
                if t["id"] in seen:
                    r.err(tw, f"tool id {t['id']!r} is used twice")
                seen.add(t["id"])
                if not t.get("does"):
                    r.warn(tw, f"{t['name']} has no does")
                if "agent" in t and not (t["agent"] in items and items[t["agent"]].get("agent")):
                    r.err(tw, f"agent {t['agent']!r} is not an item with agent: true")
                for f in ("in", "out"):
                    if f in t and not is_str_list(t[f]):
                        r.err(tw, f"{f} must be a list of strings")
                check_sources(r, tw, t.get("sources"), docs)
    if it.get("agent") and not it.get("tools") and not it.get("noTools"):
        r.warn(where, "an agent with no tools: give tools, or noTools to say why")
    check_sources(r, where, it.get("sources"), docs)
    check_links(r, where, it.get("links"))


def check_view(r: Report, v: object, view_ids: set[str], items: dict) -> dict[str, dict]:
    if not isinstance(v, dict):
        r.err("views", "every view must be an object")
        return {}
    where = f"views.{v.get('id')}"
    if v.get("layout", "auto") not in ("auto", "manual"):
        r.err(where, "layout must be auto or manual")
    if v.get("direction", "TB") not in ("TB", "LR"):
        r.err(where, "direction must be TB or LR")
    if "parent" in v and v["parent"] not in view_ids:
        r.err(where, f"parent {v['parent']!r} is not a view")
    manual = v.get("layout") == "manual"
    nodes: dict[str, dict] = {}
    for nd in v.get("nodes", []):
        if not isinstance(nd, dict) or not isinstance(nd.get("id"), str):
            r.err(where, "every node needs an id")
            continue
        nw = f"{where}.nodes.{nd['id']}"
        if nd["id"] in nodes:
            r.err(nw, "id is used twice in this view")
        if "::" in nd["id"]:
            r.err(nw, "a node id may not contain ::")
        nodes[nd["id"]] = nd
        if nd.get("kind", "plain") not in KINDS:
            r.err(nw, f"kind {nd.get('kind')!r} is not one of {sorted(KINDS)}")
        item_key = nd.get("item", nd["id"])
        item = items.get(item_key)
        if "item" in nd and item is None:
            r.err(nw, f"item {item_key!r} is not in items")
        elif item is None:
            r.warn(nw, "no item with this id: the panel shows only the box's title")
        if manual and not all(isinstance(nd.get(k), (int, float)) for k in ("x", "y")):
            r.err(nw, "a manual layout needs x and y on every node")
        if nd.get("tools") and not (item and item.get("tools")):
            r.err(nw, "tools: true needs an item with tools")
        if "open" in nd:
            o = nd["open"]
            if o == "agent":
                if not (item and item.get("agent")):
                    r.err(nw, "open: agent needs an item with agent: true")
            elif o.startswith("agent:"):
                if not (o[6:] in items and items[o[6:]].get("agent")):
                    r.err(nw, f"open {o!r}: {o[6:]!r} is not an item with agent: true")
            elif o not in view_ids:
                r.err(nw, f"open {o!r} is not a view")
    if not nodes:
        r.err(where, "has no nodes")
    for i, ed in enumerate(v.get("edges", [])):
        ew = f"{where}.edges[{i}]"
        if not isinstance(ed, dict):
            r.err(ew, "must be an object")
            continue
        for end in ("from", "to"):
            if ed.get(end) not in nodes:
                r.err(ew, f"{end} {ed.get(end)!r} is not a node of this view")
        if ed.get("kind") not in EDGE_KINDS:
            r.err(ew, f"kind {ed.get('kind')!r} must be cond, exit or absent")
        for s in ("fromSide", "toSide"):
            if s in ed and ed[s] not in SIDES:
                r.err(ew, f"{s} must be one of t, b, l, r")
        if "via" in ed and not (
            isinstance(ed["via"], list) and all(isinstance(p, list) and len(p) == 2 for p in ed["via"])
        ):
            r.err(ew, "via must be a list of [x, y] points")
    for i, g in enumerate(v.get("groups", [])):
        gw = f"{where}.groups[{i}]"
        if "nodes" in g:
            for n in g["nodes"]:
                if n not in nodes:
                    r.err(gw, f"node {n!r} is not in this view")
        elif not all(isinstance(g.get(k), (int, float)) for k in ("x", "y", "w", "h")):
            r.err(gw, "a group needs nodes, or x, y, w and h")
    return nodes


def check_design(d: object) -> Report:
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta, docs, items = d.get("meta"), d.get("docs", {}), d.get("items", {})
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIT_KIND:
        r.err("meta", f'kind must be "{KIT_KIND}": it tells a design kit what this file is')
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    if not isinstance(items, dict):
        r.err("items", "must be an object")
        items = {}
    views = d.get("views")
    if not isinstance(views, list) or not views:
        r.err("views", "must be a non-empty list")
        views = []
    view_ids: set[str] = set()
    for v in views:
        vid = v.get("id") if isinstance(v, dict) else None
        if not isinstance(vid, str) or not vid:
            r.err("views", "every view needs an id")
        elif vid in view_ids:
            r.err("views", f"id {vid!r} is used twice")
        elif vid.startswith("agent:"):
            r.err("views", f"id {vid!r}: agent: is kept for the agents' inside views")
        else:
            view_ids.add(vid)
    if "start" in d and d["start"] not in view_ids:
        r.err("start", f"{d['start']!r} is not a view")
    view_nodes = {v.get("id"): check_view(r, v, view_ids, items) for v in views if isinstance(v, dict)}
    for key, it in items.items():
        check_item(r, key, it, items, docs)
    flow_ids: set[str] = set()
    for i, f in enumerate(d.get("flows", [])):
        fw = f"flows[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not isinstance(f.get("title"), str):
            r.err(fw, "a flow needs id and title")
            continue
        if f["id"] in flow_ids:
            r.err(fw, f"id {f['id']!r} is used twice")
        flow_ids.add(f["id"])
        if f.get("view") not in view_ids:
            r.err(fw, f"view {f.get('view')!r} is not a view")
            continue
        steps = f.get("steps")
        if not isinstance(steps, list) or not steps:
            r.err(fw, "needs steps")
            continue
        for j, s in enumerate(steps):
            if not isinstance(s, dict) or s.get("node") not in view_nodes.get(f["view"], {}):
                r.err(
                    fw,
                    f"step {j + 1} names node {s.get('node') if isinstance(s, dict) else s!r}, which is not in view "
                    f"{f['view']}",
                )
    return r


def check_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    print(f"{path}")
    body, problem = extract(text)
    if problem:
        print(f"  ERROR {problem}")
        return False
    ok = True
    if "</" in body:
        print("  ERROR the JSON contains '</': write '<\\/' so the browser does not end the block early")
        ok = False
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        print(f"  ERROR the JSON does not parse: {exc}")
        return False
    print(f"  ok    the JSON parses ({len(body.splitlines())} lines)")
    for m in NETWORK.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        print(
            f"  ERROR line {line}: loads something from the network ({m.group(0)!r}); the page must be self-contained"
        )
        ok = False
    if isinstance(data, dict) and "views" not in data:
        print("  note  legacy schema (no views key): the schema checks are skipped")
        return ok
    r = check_design(data)
    for w in r.warnings:
        print(f"  warn  {w}")
    for e in r.errors:
        print(f"  ERROR {e}")
    if not r.errors:
        n_nodes = sum(len(v.get("nodes", [])) for v in data["views"])
        print(
            f"  ok    schema: {len(data['views'])} views, {n_nodes} nodes, {len(data.get('items', {}))} items, "
            f"{len(data.get('flows', []))} flows"
        )
    return ok and not r.errors


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip().split("\n\n")[1])
        return 2
    results = [check_file(Path(a)) for a in argv]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

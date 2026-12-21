"""Check a design-architecture design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (boundaries, nodes, edges, icons, views, flows,
  sources) and that every id it uses exists;
- warns about what is true of any architecture, whatever the project: a part with no owner or no
  source; a connection with no protocol; a data store nothing reads or writes; a part no
  connection names; a part outside every boundary where boundaries are used; a connection that
  crosses a trust boundary and does not say how the caller is identified; a part no view draws; a
  flow step no connection carries; an icon with no source; a part that names a technology and
  shows the neutral glyph with no reason given;
- checks the Picture draws nothing that is not in the design: every part, boundary and flow it
  names exists, and warns on a drawn flow step whose two ends are not both in the picture;
- checks the page loads nothing from the network, that no icon holds a script or an address
  outside the file, and warns when the template's placeholder words are still in the file.

It holds no project's conventions: those are the repository's own rules, which the design's
"Rules applied" card answers.

Exit status: 0 when every file passes (warnings allowed), 1 when any file has an error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OPEN = '<script type="application/json" id="design-data">'
KIT_KIND = "architecture"
KINDS = {
    "person",
    "client",
    "compute",
    "function",
    "gateway",
    "cdn",
    "queue",
    "database",
    "storage",
    "cache",
    "identity",
    "secret",
    "model",
    "monitor",
    "pipeline",
    "registry",
    "notify",
    "external",
    "other",
}
STORES = {"database", "storage", "cache"}
BOUNDARY_KINDS = {"org", "account", "region", "network", "zone", "environment", "cluster", "group"}
STATUSES = {"new", "changed", "removed", "planned"}
EDGE_KINDS = {None, "", "async", "deploy"}
SIDES = {"l", "r", "t", "b"}
LABELS = {"protocol", "auth", "words", "none"}
PICTURE_COLORS = {"blue", "orange", "purple", "red", "green", "pink", "grey"}
NETWORK = re.compile(
    r"""(?:src|href)\s*=\s*\\?["']?(?:https?:)?//|@import|url\(\s*\\?["']?(?:https?:)?//|\bfetch\(|XMLHttpRequest""",
    re.IGNORECASE,
)
ICON_UNSAFE = re.compile(r"<script|<foreignObject|\son[a-z]+\s*=|javascript:", re.IGNORECASE)
PLACEHOLDER = re.compile(r"placeholder(?!=)", re.IGNORECASE)  # not the search box's own attribute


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


def check_envs(r: Report, where: str, item: dict, envs: set[str]) -> None:
    if "envs" not in item:
        return
    if not is_str_list(item["envs"]):
        r.err(where, "envs must be a list of environment ids")
        return
    for e in item["envs"]:
        if e not in envs:
            r.err(where, f"envs names {e!r}, which is not in environments")


def chain(boundaries: dict, first: object) -> list[str]:
    """The boundaries from `first` outwards. Stops at a loop; the loop is reported elsewhere."""
    out: list[str] = []
    b = first
    while isinstance(b, str) and b in boundaries and b not in out:
        out.append(b)
        b = boundaries[b].get("in") if isinstance(boundaries[b], dict) else None
    return out


def check_icons(r: Report, icons: object) -> dict:
    if icons is None:
        return {}
    if not isinstance(icons, dict):
        r.err("icons", "must be an object")
        return {}
    for key, ic in icons.items():
        where = f"icons.{key}"
        if not isinstance(ic, dict):
            r.err(where, "must be an object")
            continue
        svg, data = ic.get("svg"), ic.get("data")
        if isinstance(svg, str):
            if not svg.lstrip().startswith("<svg") and "<svg" not in svg[:300]:
                r.err(where, "svg must be one <svg ...> element")
            if ICON_UNSAFE.search(svg):
                r.err(
                    where, "the svg holds a script, an event handler or a foreignObject: take the vendor's plain icon"
                )
            if re.search(r"""(?:href|src)\s*=\s*["'](?!#|data:)""", svg):
                r.err(where, "the svg points at an address outside the file: an icon must be whole in itself")
        elif isinstance(data, str):
            if not re.match(r"data:image/(?:png|svg\+xml|webp|jpeg|gif)[;,]", data):
                r.err(where, "data must be a data:image/... URI")
        else:
            r.err(where, "needs svg (the icon's SVG text) or data (a data:image URI)")
        if not ic.get("source"):
            r.warn(where, "has no source: which icon set or brand page was it taken from, and when?")
    return icons


def check_boundaries(r: Report, boundaries: object, icons: dict, docs: dict) -> dict:
    if boundaries is None:
        return {}
    if not isinstance(boundaries, dict):
        r.err("boundaries", "must be an object")
        return {}
    for key, b in boundaries.items():
        where = f"boundaries.{key}"
        if not isinstance(b, dict) or not isinstance(b.get("label"), str) or not b["label"]:
            r.err(where, "needs an object with a label")
            continue
        if b.get("kind", "group") not in BOUNDARY_KINDS:
            r.err(where, f"kind {b.get('kind')!r} is not one of {sorted(BOUNDARY_KINDS)}")
        if "in" in b and b["in"] not in boundaries:
            r.err(where, f"in {b['in']!r} is not in boundaries")
        if "icon" in b and b["icon"] not in icons:
            r.err(where, f"icon {b['icon']!r} is not in icons")
        if "facts" in b and not (isinstance(b["facts"], dict) and all(isinstance(v, str) for v in b["facts"].values())):
            r.err(where, "facts must be an object of strings")
        check_sources(r, where, b.get("sources"), docs)
        check_links(r, where, b.get("links"))
        seen, cur = [key], b.get("in")
        while isinstance(cur, str) and cur in boundaries and isinstance(boundaries[cur], dict):
            if cur in seen:
                r.err(where, "sits inside itself: follow in from here and it comes back")
                break
            seen.append(cur)
            cur = boundaries[cur].get("in")
    return boundaries


def check_node(r: Report, key: str, n: object, boundaries: dict, icons: dict, envs: set[str], docs: dict) -> None:
    where = f"nodes.{key}"
    if not isinstance(n, dict):
        r.err(where, "must be an object")
        return
    if not isinstance(n.get("name"), str) or not n["name"]:
        r.err(where, "needs a name")
    kind = n.get("kind", "other")
    if kind not in KINDS:
        r.err(where, f"kind {kind!r} is not one of {sorted(KINDS)}")
    if "in" in n and n["in"] not in boundaries:
        r.err(where, f"in {n['in']!r} is not in boundaries")
    if "icon" in n and n["icon"] not in icons:
        r.err(where, f"icon {n['icon']!r} is not in icons")
    if "status" in n and n["status"] not in STATUSES:
        r.err(where, f"status {n['status']!r} is not one of {sorted(STATUSES)}")
    if "refs" in n and not is_str_list(n["refs"]):
        r.err(where, "refs must be a list of strings")
    for f in ("holds", "interface"):
        if f in n and not (isinstance(n[f], str) or is_str_list(n[f])):
            r.err(where, f"{f} must be a string or a list of strings")
    if "facts" in n and not (isinstance(n["facts"], dict) and all(isinstance(v, str) for v in n["facts"].values())):
        r.err(where, "facts must be an object of strings")
    for i, f in enumerate(n.get("fails", []) if isinstance(n.get("fails", []), list) else []):
        if not isinstance(f, str) and not (isinstance(f, dict) and f.get("when")):
            r.err(f"{where}.fails[{i}]", "is a string, or an object with when (and then)")
    if "perEnv" in n:
        if not isinstance(n["perEnv"], dict):
            r.err(where, "perEnv must be an object keyed by environment id")
        else:
            for e in n["perEnv"]:
                if e not in envs:
                    r.err(where, f"perEnv names {e!r}, which is not in environments")
    if "code" in n and not (isinstance(n["code"], str) and n["code"]):
        r.err(where, "code must be the name the code uses, as a string")
    check_envs(r, where, n, envs)
    check_sources(r, where, n.get("sources"), docs)
    check_links(r, where, n.get("links"))

    # What is true of any architecture.
    if not n.get("owner"):
        r.warn(where, "has no owner: who is answerable for it?")
    if not n.get("sources"):
        r.warn(where, "has no sources: which requirement, which code, or which choice is it there for?")
    if n.get("tech") and kind != "person" and not n.get("icon") and not n.get("noIcon"):
        r.warn(
            where,
            f"names a technology ({n['tech']}) and shows the neutral glyph: fetch its owner's icon (SKILL.md, Icons), "
            "or set noIcon to the reason",
        )
    if "noIcon" in n and not (isinstance(n["noIcon"], str) and n["noIcon"]):
        r.err(where, "noIcon must be the reason, as a string")
    if boundaries and "in" not in n and kind != "person" and not n.get("outside"):
        r.warn(
            where,
            "sits in no boundary: where does it run? If outside all of them on purpose, set outside to the reason",
        )


def check_picture(r: Report, pic: object, nodes: dict, boundaries: dict, flows: list) -> None:
    """The Picture: nothing may be drawn that is not in the design."""
    if pic is None:
        return
    if not isinstance(pic, dict):
        r.err("picture", "must be an object")
        return
    drawn: list[str] = []

    def box(spec: object, where: str, inside: list[str]) -> None:
        if isinstance(spec, str):
            spec = {"node": spec}
        if not isinstance(spec, dict):
            r.err(where, "a child is a node id, or an object with node, or a box with children")
            return
        if "node" in spec:
            n = spec["node"]
            if n not in nodes:
                r.err(where, f"node {n!r} is not in nodes")
                return
            if n in drawn:
                r.err(where, f"node {n!r} is drawn twice")
            drawn.append(n)
            if "lines" in spec and not is_str_list(spec["lines"]):
                r.err(where, f"lines of {n!r} must be a list of strings")
            if inside and isinstance(nodes[n], dict):
                real = chain(boundaries, nodes[n].get("in"))
                if inside[-1] not in real:
                    r.warn(where, f"node {n!r} is drawn inside {inside[-1]!r}, a boundary it does not sit in")
            return
        b = spec.get("boundary")
        if b is not None and b not in boundaries:
            r.err(where, f"boundary {b!r} is not in boundaries")
        if spec.get("dir", "row") not in ("row", "col"):
            r.err(where, "dir must be row or col")
        if "cols" in spec and not (isinstance(spec["cols"], int) and spec["cols"] > 0):
            r.err(where, "cols must be a whole number above 0")
        if "color" in spec and spec["color"] not in PICTURE_COLORS:
            r.err(where, f"color must be one of {sorted(PICTURE_COLORS)}")
        kids = spec.get("children")
        if not isinstance(kids, list) or not kids:
            r.err(where, "a box needs children")
            return
        for i, k in enumerate(kids):
            box(k, f"{where}.children[{i}]", inside + [b] if b in boundaries else inside)

    if "layout" in pic:
        box(pic["layout"], "picture.layout", [])
    by_id = {f["id"]: f for f in flows if isinstance(f, dict) and isinstance(f.get("id"), str)}
    in_picture = set(drawn) if "layout" in pic else set(nodes)
    for i, pf in enumerate(pic.get("flows", []) if isinstance(pic.get("flows", []), list) else []):
        where = f"picture.flows[{i}]"
        if not isinstance(pf, dict) or pf.get("id") not in by_id:
            r.err(where, f"flow {pf.get('id') if isinstance(pf, dict) else pf!r} is not in flows")
            continue
        if "color" in pf and pf["color"] not in PICTURE_COLORS:
            r.err(where, f"color must be one of {sorted(PICTURE_COLORS)}")
        steps = by_id[pf["id"]].get("steps") or []
        picked = pf.get("steps")
        if picked is not None and not (isinstance(picked, list) and all(isinstance(x, int) for x in picked)):
            r.err(where, "steps must be a list of step numbers, counted from 1")
            continue
        shown = 0
        for j, s in enumerate(steps):
            if picked is not None and j + 1 not in picked:
                continue
            ok = isinstance(s, dict) and s.get("from") in in_picture and s.get("to") in in_picture
            shown += ok
            if picked is not None and not ok:
                r.warn(where, f"step {j + 1} of {pf['id']} is drawn, and its two ends are not both in the picture")
        for x in picked or []:
            if not 1 <= x <= len(steps):
                r.err(where, f"step {x} is not a step of {pf['id']}: it has {len(steps)}")
        if not shown:
            r.warn(where, f"no step of {pf['id']} has both its ends in the picture: nothing of it is drawn")
    for i, st in enumerate(pic.get("strips", []) if isinstance(pic.get("strips", []), list) else []):
        where = f"picture.strips[{i}]"
        if not isinstance(st, dict) or sum(k in st for k in ("chain", "cards", "list")) != 1:
            r.err(where, "a strip has exactly one of chain, cards or list")
            continue
        if "color" in st and st["color"] not in PICTURE_COLORS:
            r.err(where, f"color must be one of {sorted(PICTURE_COLORS)}")
        kind = next(k for k in ("chain", "cards", "list") if k in st)
        for x in st[kind] if isinstance(st[kind], list) else []:
            ident = x if isinstance(x, str) else x.get("id") if isinstance(x, dict) else None
            if isinstance(ident, str) and ident.startswith("b:"):
                if kind != "list":
                    r.err(where, f"{ident!r}: a boundary can sit in a list, not in a {kind}")
                elif ident[2:] not in boundaries:
                    r.err(where, f"{ident!r} is not in boundaries")
            elif ident not in nodes:
                r.err(where, f"{ident!r} is not in nodes")
    routes = pic.get("routes", {})
    if not isinstance(routes, dict):
        r.err("picture.routes", "must be an object")
    else:
        for key, h in routes.items():
            m = re.match(r"^(.+?):(.+)>(.+)$", key)
            if not m or m.group(1) not in by_id or m.group(2) not in nodes or m.group(3) not in nodes:
                r.err("picture.routes", f"{key!r} must be <flow id>:<from node>><to node>, all in the design")
            elif not isinstance(h, dict) or any(h.get(s2, "l") not in SIDES for s2 in ("fromSide", "toSide")):
                r.err("picture.routes", f"{key!r}: fromSide and toSide are one of l, r, t, b")


def check_design(d: object) -> Report:
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta, docs, nodes = d.get("meta"), d.get("docs", {}), d.get("nodes")
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIT_KIND:
        r.err("meta", f'kind must be "{KIT_KIND}": it tells a design kit what this file is')
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    diagram = d.get("diagram", {})
    if not isinstance(diagram, dict):
        r.err("diagram", "must be an object")
    else:
        if diagram.get("direction", "LR") not in ("TB", "LR"):
            r.err("diagram", "direction must be LR or TB")
        if diagram.get("labels", "protocol") not in LABELS:
            r.err("diagram", f"labels must be one of {sorted(LABELS)}")
    envs: set[str] = set()
    for i, e in enumerate(d.get("environments", []) if isinstance(d.get("environments", []), list) else []):
        if not isinstance(e, dict) or not isinstance(e.get("id"), str):
            r.err(f"environments[{i}]", "an environment needs an id")
        elif e["id"] in envs:
            r.err(f"environments[{i}]", f"id {e['id']!r} is used twice")
        else:
            envs.add(e["id"])
    icons = check_icons(r, d.get("icons"))
    boundaries = check_boundaries(r, d.get("boundaries"), icons, docs)
    if not isinstance(nodes, dict) or not nodes:
        r.err("nodes", "must be a non-empty object")
        return r
    codes: dict[str, str] = {}
    for key, n in nodes.items():
        if isinstance(n, dict):
            for nm in {n.get("code"), n.get("name")} - {None}:
                if isinstance(nm, str) and nm in codes:
                    r.warn(
                        f"nodes.{key}",
                        f"the name {nm!r} is also {codes[nm]}'s: another design that links to it by name cannot tell "
                        "them apart",
                    )
                elif isinstance(nm, str):
                    codes[nm] = key
        if key[:2] in ("b:", "e:", "x:"):
            r.err(f"nodes.{key}", "a node id may not start with b:, e: or x:")
        check_node(r, key, n, boundaries, icons, envs, docs)
    used_bounds: set[str] = set()
    for n in nodes.values():
        if isinstance(n, dict):
            used_bounds.update(chain(boundaries, n.get("in")))
    for b in boundaries:
        if b not in used_bounds:
            r.warn(f"boundaries.{b}", "holds no part")

    # Connections.
    edges = d.get("edges", [])
    if not isinstance(edges, list):
        r.err("edges", "must be a list")
        edges = []
    linked: set[str] = set()
    pairs: set[tuple[str, str]] = set()
    edge_ids: set[str] = set()
    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            r.err(f"edges[{i}]", "must be an object")
            continue
        a, b = e.get("from"), e.get("to")
        where = f"edges[{i}] {a} → {b}"
        ok = True
        for end, v in (("from", a), ("to", b)):
            if v not in nodes or not isinstance(nodes[v], dict):
                r.err(where, f"{end} {v!r} is not in nodes")
                ok = False
        if a == b and ok:
            r.err(where, "a connection needs two different ends")
        if "id" in e:
            if e["id"] in edge_ids:
                r.err(where, f"id {e['id']!r} is used twice")
            edge_ids.add(e["id"])
        if e.get("kind") not in EDGE_KINDS:
            r.err(where, f"kind {e.get('kind')!r} must be async, deploy or absent")
        if "status" in e and e["status"] not in STATUSES:
            r.err(where, f"status {e['status']!r} is not one of {sorted(STATUSES)}")
        check_envs(r, where, e, envs)
        check_sources(r, where, e.get("sources"), docs)
        check_links(r, where, e.get("links"))
        if not ok:
            continue
        linked.update((a, b))
        pairs.update(((a, b), (b, a)))
        if not e.get("protocol"):
            r.warn(where, "has no protocol: how does one reach the other?")
        if not e.get("auth"):
            ca, cb = chain(boundaries, nodes[a].get("in")), chain(boundaries, nodes[b].get("in"))
            crossed = [x for x in ca + cb if (x in ca) != (x in cb) and boundaries[x].get("trust")]
            if crossed:
                names = ", ".join(boundaries[x]["label"] for x in crossed)
                r.warn(
                    where,
                    f"crosses the trust boundary {names} and has no auth: how is the caller identified? Write 'none: "
                    "public' if it is not",
                )
    for key, n in nodes.items():
        if not isinstance(n, dict) or key in linked:
            continue
        if n.get("kind") in STORES:
            r.warn(f"nodes.{key}", "is a data store that nothing reads or writes: which part uses it?")
        elif len(nodes) > 1 and not n.get("alone"):
            r.warn(f"nodes.{key}", "no connection names it: if it stands alone on purpose, set alone to the reason")

    # Views.
    drawn: set[str] = set()
    view_ids: set[str] = set()
    flow_ids = {f.get("id") for f in d.get("flows", []) if isinstance(f, dict)}
    views = d.get("views", [])
    if not isinstance(views, list):
        r.err("views", "must be a list")
        views = []
    if not views:
        drawn = set(nodes)
    for i, v in enumerate(views):
        where = f"views[{i}]"
        if not isinstance(v, dict) or not isinstance(v.get("id"), str):
            r.err(where, "a view needs an id")
            continue
        where = f"views.{v['id']}"
        if v["id"] in view_ids:
            r.err(where, "the id is used twice")
        view_ids.add(v["id"])
        if "nodes" not in v:
            drawn = set(nodes)
        elif not is_str_list(v["nodes"]) or not v["nodes"]:
            r.err(where, "nodes must be a non-empty list of node ids")
        else:
            for n in v["nodes"]:
                if n not in nodes:
                    r.err(where, f"node {n!r} is not in nodes")
            drawn.update(v["nodes"])
        for b in v.get("folded", []) if isinstance(v.get("folded", []), list) else []:
            if b not in boundaries:
                r.err(where, f"folded names {b!r}, which is not in boundaries")
        if "flow" in v and v["flow"] not in flow_ids:
            r.err(where, f"flow {v['flow']!r} is not in flows")
        if v.get("direction", "LR") not in ("TB", "LR"):
            r.err(where, "direction must be LR or TB")
        hints = v.get("hints", {})
        if not isinstance(hints, dict):
            r.err(where, "hints must be an object")
            continue
        for hk, h in hints.items():
            if hk not in nodes and hk not in boundaries and hk not in edge_ids:
                r.err(where, f"hints names {hk!r}, which is no node, boundary or edge id")
            elif isinstance(h, dict):
                for s in ("fromSide", "toSide"):
                    if s in h and h[s] not in SIDES:
                        r.err(where, f"hints.{hk}.{s} must be one of l, r, t, b")
                if "direction" in h and h["direction"] not in ("TB", "LR"):
                    r.err(where, f"hints.{hk}.direction must be LR or TB")
    if isinstance(d.get("start"), str) and views and d["start"] not in view_ids:
        r.err("start", f"{d['start']!r} is not a view id")
    for key in nodes:
        if key not in drawn:
            r.warn(f"nodes.{key}", "no view draws it")

    check_picture(
        r, d.get("picture"), nodes, boundaries, d.get("flows", []) if isinstance(d.get("flows", []), list) else []
    )

    # Flows.
    seen_flows: set[str] = set()
    for i, f in enumerate(d.get("flows", []) if isinstance(d.get("flows", []), list) else []):
        fw = f"flows[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not isinstance(f.get("title"), str):
            r.err(fw, "a flow needs id and title")
            continue
        fw = f"flows.{f['id']}"
        if f["id"] in seen_flows:
            r.err(fw, "the id is used twice")
        seen_flows.add(f["id"])
        if "view" in f and f["view"] not in view_ids:
            r.err(fw, f"view {f['view']!r} is not a view id")
        steps = f.get("steps")
        if not isinstance(steps, list) or not steps:
            r.err(fw, "needs steps")
            continue
        for j, s in enumerate(steps):
            if not isinstance(s, dict):
                r.err(fw, f"step {j + 1} must be an object")
                continue
            named = [s.get(k) for k in ("from", "to", "at") if k in s]
            if not (("from" in s and "to" in s) or "at" in s):
                r.err(fw, f"step {j + 1} needs from and to, or at")
            for n in named:
                if n not in nodes:
                    r.err(fw, f"step {j + 1} names node {n!r}, which is not in nodes")
            if (
                "from" in s
                and "to" in s
                and s["from"] in nodes
                and s["to"] in nodes
                and (s["from"], s["to"]) not in pairs
            ):
                r.warn(fw, f"step {j + 1} goes from {s['from']} to {s['to']}, and no connection joins them")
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
    r = check_design(data)
    if path.name != "template.html":
        lines = sorted({text.count("\n", 0, m.start()) + 1 for m in PLACEHOLDER.finditer(text)})
        if lines:
            shown = ", ".join(str(n) for n in lines[:8]) + (", ..." if len(lines) > 8 else "")
            r.warn("file", f"the word 'placeholder' is still on line {shown}: is some of the template's example left?")
    for w in r.warnings:
        print(f"  warn  {w}")
    for e in r.errors:
        print(f"  ERROR {e}")
    if not r.errors:
        nodes = [n for n in data["nodes"].values() if isinstance(n, dict)]
        with_icon = sum(1 for n in nodes if n.get("icon"))
        print(
            f"  ok    architecture: {len(nodes)} parts ({with_icon} with a vendor's icon), "
            f"{len(data.get('boundaries', {}))} boundaries, {len(data.get('edges', []))} connections, "
            f"{len(data.get('views', []))} views, {len(data.get('flows', []))} flows, {len(data.get('icons', {}))} "
            "icons"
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

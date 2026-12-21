"""Check a design-flowchart design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (meta.kind, actors, processes, nodes, edges, flows,
  sources, links to other designs) and that every id it names exists;
- reports as errors what is wrong in any flowchart, whatever the project: no start or more than
  one, a node nothing reaches, a node with no way out that is not an end, a node from which no end
  can be reached (a loop with no exit), a decision with fewer than two ways out, an answer with no
  label or the same label twice, a way out of an end or into a start;
- warns about what is a question to answer: a step with no one to do it, a decision with no
  question or no decider, a wait that does not say what happens when nothing comes, an end that
  does not say what it means, a loop that does not say what stops it, a step with several
  unlabelled ways out;
- checks the page loads nothing from the network, and warns when the template's placeholder
  words are still in the file.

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
KINDS = {"start", "step", "decision", "wait", "sub", "end"}
ACTOR_KINDS = {"person", "service", "job", "model", "external"}
DECIDERS = {"rule", "model", "person"}
WAITS = {"person", "timer", "external"}
OUTCOMES = {"ok", "fail", "other"}
EDGE_KINDS = {None, "", "error", "timeout"}
SIDES = {"t", "b", "l", "r"}
KIND = "flowchart"  # meta.kind: what a design kit's hub reads to know which page this is
LINK_KINDS = {"database", "langgraph", "architecture", "request-flow", "release-pipeline", "flowchart"}
PATH_CAP = 3000  # the page stops counting paths here too
NETWORK = re.compile(
    r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|@import|url\(\s*["']?(?:https?:)?//|\bfetch\(|XMLHttpRequest""",
    re.IGNORECASE,
)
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
        self.counts: list[str] = []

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
    """What the element is in other designs: the other design's kind, and the name as it writes it."""
    if links is None:
        return
    if not isinstance(links, list):
        r.err(where, "links must be a list")
        return
    for i, link in enumerate(links):
        if not isinstance(link, dict) or not isinstance(link.get("name"), str) or not link["name"]:
            r.err(where, f"link {i + 1} needs kind and name")
        elif link.get("kind") not in LINK_KINDS:
            r.err(where, f"link {i + 1}: kind {link.get('kind')!r} is not one of {sorted(LINK_KINDS)}")
        elif "note" in link and not isinstance(link["note"], str):
            r.err(where, f"link {i + 1}: note must be a string")


def check_node(r: Report, where: str, nd: dict, actors: dict, process_ids: set[str], docs: dict) -> None:
    kind = nd.get("kind", "step")
    if kind not in KINDS:
        r.err(where, f"kind {kind!r} is not one of {sorted(KINDS)}")
    if not isinstance(nd.get("title"), str) or not nd["title"]:
        r.err(where, "needs a title")
    if "actor" in nd and nd["actor"] not in actors:
        r.err(where, f"actor {nd['actor']!r} is not in actors")
    for f in ("reads", "changes", "refs"):
        if f in nd and not is_str_list(nd[f]):
            r.err(where, f"{f} must be a list of strings")
    for f in (
        "status",
        "question",
        "means",
        "waitsFor",
        "timeout",
        "trigger",
        "oneLine",
        "desc",
        "note",
        "sub",
        "rule",
        "name",
    ):
        if f in nd and not isinstance(nd[f], str):
            r.err(where, f"{f} must be a string")
    if "decidedBy" in nd and nd["decidedBy"] not in DECIDERS:
        r.err(where, f"decidedBy {nd['decidedBy']!r} is not one of {sorted(DECIDERS)}")
    if "waitFor" in nd and nd["waitFor"] not in WAITS:
        r.err(where, f"waitFor {nd['waitFor']!r} is not one of {sorted(WAITS)}")
    if "outcome" in nd and nd["outcome"] not in OUTCOMES:
        r.err(where, f"outcome {nd['outcome']!r} is not one of {sorted(OUTCOMES)}")
    if "process" in nd and nd["process"] not in process_ids:
        r.err(where, f"process {nd['process']!r} is not a process of this design")
    check_sources(r, where, nd.get("sources"), docs)
    check_links(r, where, nd.get("links"))

    # What is a question to answer, in any flowchart.
    if kind in ("step", "wait", "sub", "decision") and not nd.get("actor"):
        what = "who or what decides?" if kind == "decision" else "who or what does it?"
        r.warn(where, f"names no actor: {what}")
    if kind == "decision":
        if not nd.get("question"):
            r.warn(where, "has no question: what does it ask?")
        if not nd.get("decidedBy"):
            r.warn(where, "has no decidedBy: a rule in code, a model or a person?")
    if kind == "wait" and not nd.get("timeout"):
        r.warn(where, "has no timeout: what happens when nothing comes?")
    if kind == "end":
        if not nd.get("means"):
            r.warn(where, "has no means: what does ending here mean?")
        if not nd.get("outcome"):
            r.warn(where, "has no outcome: ok, fail or other?")
    if kind == "sub" and not nd.get("process"):
        r.warn(where, "opens no process: name the one it stands for, or say in note why it is not drawn")


def count_paths(start: str, out: dict[str, list[dict]], kinds: dict[str, str]) -> tuple[int, bool]:
    """Paths from the start to an end that pass no node twice, as the page counts them."""
    total = 0
    over = False
    on = {start}

    def go(node: str) -> None:
        nonlocal total, over
        if total >= PATH_CAP:
            over = True
            return
        if kinds[node] == "end":
            total += 1
            return
        for e in out[node]:
            if e["to"] in on:
                continue
            on.add(e["to"])
            go(e["to"])
            on.discard(e["to"])

    go(start)
    return total, over


def count_loops(start: str, order: list[str], fwd: dict[str, list[str]]) -> int:
    """The ways that go back to a node already passed, as the page counts loops: walking from the
    start, each way that leads to a node still on the walk's own trail."""
    seen: set[str] = set()
    on: set[str] = set()
    back = 0
    for root in [start] + order:
        if root in seen:
            continue
        seen.add(root)
        on.add(root)
        work = [(root, iter(fwd[root]))]
        while work:
            node, it = work[-1]
            for nxt in it:
                if nxt == node or nxt in on:
                    back += 1
                elif nxt not in seen:
                    seen.add(nxt)
                    on.add(nxt)
                    work.append((nxt, iter(fwd[nxt])))
                    break
            else:
                on.discard(node)
                work.pop()
    return back


def reach(starts: list[str], step: dict[str, list[str]]) -> set[str]:
    seen = set(starts)
    todo = list(starts)
    while todo:
        for nxt in step[todo.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def cycles(nodes: list[str], fwd: dict[str, list[str]]) -> list[list[str]]:
    """The groups of nodes that can each reach every other (Tarjan): one per loop, or knot of loops."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    found: list[list[str]] = []
    counter = 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(fwd[root]))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            node, it = work[-1]
            pushed = False
            for nxt in it:
                if nxt not in index:
                    index[nxt] = low[nxt] = counter
                    counter += 1
                    stack.append(nxt)
                    on.add(nxt)
                    work.append((nxt, iter(fwd[nxt])))
                    pushed = True
                    break
                if nxt in on:
                    low[node] = min(low[node], index[nxt])
            if pushed:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[node])
            if low[node] == index[node]:
                group = []
                while True:
                    top = stack.pop()
                    on.discard(top)
                    group.append(top)
                    if top == node:
                        break
                if len(group) > 1 or node in fwd[node]:
                    found.append(group)
    return found


def check_process(r: Report, p: dict, actors: dict, process_ids: set[str], docs: dict) -> dict[str, dict]:
    where = f"processes.{p.get('id')}"
    if p.get("direction", "TB") not in ("TB", "LR"):
        r.err(where, "direction must be TB or LR")
    for f in ("label", "title", "sub", "trigger", "subject", "desc", "note", "name"):
        if f in p and not isinstance(p[f], str):
            r.err(where, f"{f} must be a string")
    check_sources(r, where, p.get("sources"), docs)
    check_links(r, where, p.get("links"))
    nodes: dict[str, dict] = {}
    for i, nd in enumerate(p.get("nodes", []) if isinstance(p.get("nodes"), list) else []):
        if not isinstance(nd, dict) or not isinstance(nd.get("id"), str) or not nd["id"]:
            r.err(f"{where}.nodes[{i}]", "a node needs an id")
            continue
        nw = f"{where}.{nd['id']}"
        if nd["id"] in nodes:
            r.err(nw, "the id is used twice in this process")
            continue
        if nd["id"].startswith("edge:") or "::" in nd["id"]:
            r.err(nw, "a node id may not start with edge: or contain :: (both are kept for select ids)")
        nodes[nd["id"]] = nd
        check_node(r, nw, nd, actors, process_ids, docs)
    if not nodes:
        r.err(where, "has no nodes")
        return nodes
    kinds = {k: v.get("kind", "step") for k, v in nodes.items()}
    out: dict[str, list[dict]] = {k: [] for k in nodes}
    inc: dict[str, list[dict]] = {k: [] for k in nodes}
    edge_ids: set[str] = set()
    edges = p.get("edges", [])
    if not isinstance(edges, list):
        r.err(where, "edges must be a list")
        edges = []
    for i, ed in enumerate(edges):
        ew = f"{where}.edges[{i}]"
        if not isinstance(ed, dict):
            r.err(ew, "must be an object")
            continue
        a, b = ed.get("from"), ed.get("to")
        ew = f"{where}.edges[{i}] {a} → {b}"
        ok = True
        for end, v in (("from", a), ("to", b)):
            if v not in nodes:
                r.err(ew, f"{end} {v!r} is not a node of this process")
                ok = False
        if "id" in ed:
            if ed["id"] in edge_ids:
                r.err(ew, f"id {ed['id']!r} is used twice")
            edge_ids.add(ed["id"])
        if ed.get("kind") not in EDGE_KINDS:
            r.err(ew, f"kind {ed.get('kind')!r} must be error, timeout or absent")
        for f in ("label", "says", "stops"):
            if f in ed and not isinstance(ed[f], str):
                r.err(ew, f"{f} must be a string")
        for s in ("fromSide", "toSide"):
            if s in ed and ed[s] not in SIDES:
                r.err(ew, f"{s} must be one of t, b, l, r")
        if "via" in ed and not (
            isinstance(ed["via"], list) and all(isinstance(q, list) and len(q) == 2 for q in ed["via"])
        ):
            r.err(ew, "via must be a list of [x, y] points")
        check_sources(r, ew, ed.get("sources"), docs)
        if ok:
            out[a].append(ed)
            inc[b].append(ed)

    # What is wrong in any flowchart.
    starts = [k for k, v in kinds.items() if v == "start"]
    ends = [k for k, v in kinds.items() if v == "end"]
    if not starts:
        r.err(where, "has no start: one node of kind start says what sets the process off")
    elif len(starts) > 1:
        r.err(
            where,
            f"has {len(starts)} starts ({', '.join(starts)}): a process starts in one place; a second trigger is a "
            "second process",
        )
    if not ends:
        r.err(where, "has no end")
    fwd = {k: [e["to"] for e in out[k]] for k in nodes}
    rev = {k: [e["from"] for e in inc[k]] for k in nodes}
    reached = reach(starts[:1], fwd) if starts else set(nodes)
    can_end = reach(ends, rev) if ends else set()
    for k, nd in nodes.items():
        nw = f"{where}.{k}"
        kind = kinds[k]
        if kind == "start" and inc[k]:
            r.err(nw, "a way leads into the start")
        if kind == "end" and out[k]:
            r.err(nw, "a way leads out of an end: an end is where the process stops")
        if starts and k not in reached:
            r.err(nw, "an end nothing reaches" if kind == "end" else "nothing reaches it from the start")
        if kind != "end" and not out[k]:
            r.err(nw, "has no way out and is not an end")
        elif kind != "end" and ends and k not in can_end:
            r.err(nw, "no end can be reached from it: a loop with no exit")
        if kind == "decision":
            if len(out[k]) < 2:
                r.err(nw, f"a decision with {len(out[k])} way out: it needs one per answer, two at least")
            labels = [e.get("label") for e in out[k]]
            if any(not label for label in labels):
                r.err(nw, "an answer has no label: every way out of a decision says which answer it is")
            named = [label for label in labels if label]
            if len(set(named)) != len(named):
                r.err(nw, "two ways out carry the same answer")
        elif kind != "end":
            bare = [e for e in out[k] if not e.get("label") and not e.get("kind")]
            if len(bare) > 1:
                r.warn(nw, f"has {len(bare)} unlabelled ways out and is not a decision: which one is taken, and when?")
            if kind == "wait" and nd.get("timeout") and not any(e.get("kind") == "timeout" for e in out[k]):
                r.warn(nw, "says what happens when nothing comes, but no way out is of kind timeout: where does it go?")
    for group in cycles(list(nodes), fwd):
        inside = set(group)
        loop_edges = [e for k in group for e in out[k] if e["to"] in inside]
        if not any(e.get("stops") for e in loop_edges):
            r.warn(
                where,
                f"the loop through {', '.join(sorted(group))} does not say what stops it: set stops on the way that "
                "goes back",
            )
    if not p.get("trigger") and not any(nodes[s].get("trigger") for s in starts):
        r.warn(where, "has no trigger: what starts it?")
    if not p.get("sources") and not any(nd.get("sources") for nd in nodes.values()):
        r.warn(where, "cites no source: which requirement, code or choice is it drawn from?")
    if len(starts) == 1:
        total, over = count_paths(starts[0], out, kinds)
        steps = sum(1 for v in kinds.values() if v in ("step", "wait", "sub"))
        decisions = sum(1 for v in kinds.values() if v == "decision")
        r.counts.append(
            f"{p.get('id')}: {steps} steps, {decisions} decisions, {len(ends)} ends, "
            f"{total}{'+' if over else ''} paths, {count_loops(starts[0], list(nodes), fwd)} loops"
        )
    return nodes


def check_design(d: object) -> Report:
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta, docs = d.get("meta"), d.get("docs", {})
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    if not isinstance(meta, dict) or meta.get("kind") != KIND:
        got = meta.get("kind") if isinstance(meta, dict) else None
        r.err("meta", f"kind must be {KIND!r} (it is {got!r}): a design kit reads it to know what the page is")
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    diagram = d.get("diagram", {})
    if not isinstance(diagram, dict):
        r.err("diagram", "must be an object")
    elif diagram.get("direction", "TB") not in ("TB", "LR"):
        r.err("diagram", "direction must be TB or LR")
    actors: dict[str, dict] = {}
    for i, a in enumerate(d.get("actors", []) if isinstance(d.get("actors", []), list) else []):
        aw = f"actors[{i}]"
        if not isinstance(a, dict) or not isinstance(a.get("id"), str) or not isinstance(a.get("label"), str):
            r.err(aw, "an actor needs id and label")
        elif a["id"] in actors:
            r.err(aw, f"id {a['id']!r} is used twice")
        else:
            actors[a["id"]] = a
            if "kind" in a and a["kind"] not in ACTOR_KINDS:
                r.err(aw, f"kind {a['kind']!r} is not one of {sorted(ACTOR_KINDS)}")
            if "name" in a and not isinstance(a["name"], str):
                r.err(aw, "name must be a string")
            elif a.get("kind") in ("service", "job", "model", "external") and not a.get("name"):
                r.warn(aw, f"{a['label']} has no name: what do the code and the other designs call it, exactly?")
            check_links(r, aw, a.get("links"))
    processes = d.get("processes")
    if not isinstance(processes, list) or not processes:
        r.err("processes", "must be a non-empty list")
        return r
    process_ids: set[str] = set()
    for p in processes:
        pid = p.get("id") if isinstance(p, dict) else None
        if not isinstance(pid, str) or not pid:
            r.err("processes", "every process needs an id")
        elif pid in process_ids:
            r.err("processes", f"id {pid!r} is used twice")
        elif "::" in pid:
            r.err("processes", f"id {pid!r}: a process id may not contain :: (it is kept for select ids)")
        else:
            process_ids.add(pid)
    if "start" in d and d["start"] not in process_ids:
        r.err("start", f"{d['start']!r} is not a process")
    nodes_of: dict[str, dict[str, dict]] = {}
    edges_of: dict[str, set[tuple[str, str]]] = {}
    used: set[str] = set()
    for p in processes:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str):
            continue
        nodes_of[p["id"]] = check_process(r, p, actors, process_ids, docs)
        edges_of[p["id"]] = {(e.get("from"), e.get("to")) for e in p.get("edges", []) if isinstance(e, dict)}
        used.update(nd["actor"] for nd in nodes_of[p["id"]].values() if nd.get("actor"))
        for nd in nodes_of[p["id"]].values():
            if nd.get("process") == p["id"]:
                r.err(f"processes.{p['id']}.{nd['id']}", "opens the process it is in")
    for a in actors:
        if a not in used:
            r.warn(f"actors.{a}", "does nothing in any process")
    flow_ids: set[str] = set()
    for i, f in enumerate(d.get("flows", []) if isinstance(d.get("flows", []), list) else []):
        fw = f"flows[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not isinstance(f.get("title"), str):
            r.err(fw, "a named path needs id and title")
            continue
        fw = f"flows.{f['id']}"
        if f["id"] in flow_ids:
            r.err(fw, "the id is used twice")
        flow_ids.add(f["id"])
        if f.get("process") not in nodes_of:
            r.err(fw, f"process {f.get('process')!r} is not a process")
            continue
        steps = f.get("steps")
        if not isinstance(steps, list) or not steps or not all(isinstance(s, dict) for s in steps):
            r.err(fw, "needs steps, each an object with node")
            continue
        ids = [s.get("node") for s in steps]
        nodes = nodes_of[f["process"]]
        bad = [n for n in ids if n not in nodes]
        for n in bad:
            r.err(fw, f"node {n!r} is not in process {f['process']}")
        if bad:
            continue
        for a, b in zip(ids, ids[1:]):
            if (a, b) not in edges_of[f["process"]]:
                r.err(fw, f"no way leads from {a} to {b}")
        if nodes[ids[0]].get("kind", "step") != "start":
            r.warn(fw, "does not begin at the start")
        if nodes[ids[-1]].get("kind", "step") != "end":
            r.warn(fw, "does not finish at an end")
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
        for c in r.counts:
            print(f"  ok    {c}")
        print(
            f"  ok    schema: {len(data['processes'])} processes, {len(data.get('actors', []))} actors, "
            f"{len(data.get('flows', []))} named paths"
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

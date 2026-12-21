"""Check a design-request-flow design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (participants, groups, scenarios, steps, sources)
  and that every id it uses exists;
- reports what is wrong in any request flow, whatever the project: a message to or from a
  participant that does not exist, a return with no call waiting for it, a frame that closes
  before it opens or never closes, a branch outside its frame;
- warns about what is a question in any request flow: a participant no message touches, a design
  with no failure path, a call that waits and whose answer is not drawn, a call sent again on
  failure with nothing that makes a second copy safe, a call that waits longer than the call it
  is made inside, a frame with nothing in it;
- checks what a design kit needs: meta.kind is "request-flow", and every links entry names a kind
  of design and a name;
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
PART_KINDS = {"person", "client", "service", "store", "queue", "external"}
MSG_KINDS = {"sync", "async", "return", "stream"}
SCEN_KINDS = {"main", "alternative", "failure"}
FRAME_KINDS = {"alt", "opt", "loop", "par", "break", "critical", "tx"}
DETAILS = {"full", "labels", "calls"}
KIND = "request-flow"  # meta.kind: what a design kit's hub reads to know which page this is
LINK_KINDS = {"database", "langgraph", "architecture", "flowchart", "release-pipeline", "request-flow"}
BRANCH_WORD = {"alt": "else", "par": "and"}
NETWORK = re.compile(
    r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|@import|url\(\s*["']?(?:https?:)?//|\bfetch\(|\bnew\s+XMLHttpRequest""",
    re.IGNORECASE,
)
# "new XMLHttpRequest", not the bare word: a design may name it when the code it describes uses it
PLACEHOLDER = re.compile(r"placeholder(?!=)", re.IGNORECASE)  # not the search box's own attribute
DURATION = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(ms|milliseconds?|s|sec|seconds?|min|minutes?|h|hours?)\b", re.IGNORECASE)
UNIT_MS = {"ms": 1, "mi": 60_000, "s": 1000, "h": 3_600_000}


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


def is_text(v: object) -> bool:
    """A string, or a list of strings: what a message sends or returns."""
    return isinstance(v, str) or is_str_list(v)


def millis(v: object) -> float | None:
    """A duration that starts with a number and a unit ("10 s", "250 ms"), in milliseconds."""
    m = DURATION.match(v) if isinstance(v, str) else None
    if not m:
        return None
    unit = m.group(2).lower()
    key = "ms" if unit.startswith("ms") or unit.startswith("milli") else "mi" if unit.startswith("mi") else unit[0]
    return float(m.group(1)) * UNIT_MS[key]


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
    """links: what the same thing is called in another design of the kit."""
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


def check_participant(r: Report, key: str, p: object, groups: set[str], docs: dict) -> None:
    where = f"participants.{key}"
    if not isinstance(p, dict):
        r.err(where, "must be an object")
        return
    if not isinstance(p.get("name"), str) or not p["name"]:
        r.err(where, "needs a name: the one the code uses")
    if p.get("kind", "service") not in PART_KINDS:
        r.err(where, f"kind {p.get('kind')!r} is not one of {sorted(PART_KINDS)}")
    if "group" in p and p["group"] not in groups:
        r.err(where, f"group {p['group']!r} is not in groups")
    if "facts" in p and not (isinstance(p["facts"], dict) and all(isinstance(v, str) for v in p["facts"].values())):
        r.err(where, "facts must be an object of strings")
    if "refs" in p and not is_str_list(p["refs"]):
        r.err(where, "refs must be a list of strings")
    check_sources(r, where, p.get("sources"), docs)
    check_links(r, where, p.get("links"))


def check_scenario(
    r: Report, i: int, sc: object, parts: dict, docs: dict, scen_ids: set[str], touched: set[str]
) -> dict:
    """Check one scenario; return what it holds: messages, frames, whether it shows a failure."""
    found = {"messages": 0, "frames": 0, "tx": 0, "fails": False}
    where = f"scenarios[{i}]"
    if not isinstance(sc, dict) or not isinstance(sc.get("id"), str) or not isinstance(sc.get("title"), str):
        r.err(where, "a scenario needs id and title")
        return found
    where = f"scenarios.{sc['id']}"
    if ":" in sc["id"]:  # which also keeps "::" for the select ids of its messages
        r.err(where, "an id may not hold a colon: the page's address uses it")
    if sc.get("kind", "main") not in SCEN_KINDS:
        r.err(where, f"kind {sc.get('kind')!r} is not one of {sorted(SCEN_KINDS)}")
    found["fails"] = sc.get("kind") == "failure"
    if "basedOn" in sc and (sc["basedOn"] not in scen_ids or sc["basedOn"] == sc["id"]):
        r.err(where, f"basedOn {sc['basedOn']!r} is not another scenario")
    listed = sc.get("participants")
    if listed is not None:
        if not is_str_list(listed):
            r.err(where, "participants must be a list of participant ids")
            listed = None
        else:
            for p in listed:
                if p not in parts:
                    r.err(where, f"participants names {p!r}, which is not in participants")
    if "refs" in sc and not is_str_list(sc["refs"]):
        r.err(where, "refs must be a list of strings")
    check_sources(r, where, sc.get("sources"), docs)
    check_links(r, where, sc.get("links"))
    steps = sc.get("steps")
    if not isinstance(steps, list) or not steps:
        r.err(where, "needs steps")
        return found

    def need(pid: object, at: str, what: str) -> bool:
        if pid not in parts:
            r.err(at, f"{what} {pid!r} is not in participants")
            return False
        if listed is not None and pid not in listed:
            r.err(at, f"{what} {pid!r} is not in this scenario's participants")
        touched.add(pid)  # type: ignore[arg-type]
        return True

    stack: list[dict] = []  # the frames open now: kind, where it opened, how many steps it holds
    waiting: list[dict] = []  # calls that wait for their answer
    ids: set[str] = set()
    number = 0
    for j, s in enumerate(steps):
        at = f"{where}.steps[{j + 1}]"
        if not isinstance(s, dict):
            r.err(at, "a step must be an object")
            continue
        if "frame" in s:
            kind = s["frame"]
            if kind not in FRAME_KINDS:
                r.err(at, f"frame {kind!r} is not one of {sorted(FRAME_KINDS)}")
            if kind == "tx":
                found["tx"] += 1
                if "on" not in s:
                    r.warn(at, "the transaction has no on: which participant holds it?")
                else:
                    need(s["on"], at, "on")
            elif not s.get("label") and kind in ("alt", "opt", "loop", "break"):
                r.warn(at, f"the {kind} frame has no label: when does it happen?")
            found["frames"] += 1
            stack.append({"kind": kind, "at": at, "held": 0, "branch": 0})
        elif "else" in s or "and" in s:
            word = "else" if "else" in s else "and"
            if not stack:
                r.err(at, f"{word} with no frame open")
            elif BRANCH_WORD.get(stack[-1]["kind"]) != word:
                r.err(at, f"{word} inside a {stack[-1]['kind']} frame: else belongs to alt, and to par")
            else:
                if not stack[-1]["branch"]:
                    r.warn(at, "the branch before this one has nothing in it")
                stack[-1]["branch"] = 0
        elif "end" in s:
            if not stack:
                r.err(at, "a frame closes here that was never opened")
                continue
            frame = stack.pop()
            if isinstance(s["end"], str) and s["end"] and s["end"] != frame["kind"]:
                r.err(at, f"closes {s['end']!r}, but the frame open here is the {frame['kind']} of {frame['at']}")
            if "result" in s and s["result"] not in ("commit", "rollback"):
                r.err(at, "result must be commit or rollback")
            if s.get("result") == "rollback":
                found["fails"] = True
            if not frame["held"]:
                r.warn(frame["at"], "the frame has nothing in it")
            elif not frame["branch"]:
                r.warn(at, "the last branch of this frame has nothing in it")
        elif "note" in s and "from" not in s:
            if not isinstance(s["note"], str) or not s["note"]:
                r.err(at, "a note needs text")
            over = s.get("over")
            for p in over if isinstance(over, list) else [] if over is None else [over]:
                need(p, at, "over")
            for f in stack:
                f["held"] += 1
            if stack:
                stack[-1]["branch"] += 1
        elif "from" in s or "to" in s:
            number += 1
            at = f"{where} message {number}"
            ok = need(s.get("from"), at, "from") & need(s.get("to"), at, "to")
            if not isinstance(s.get("label"), str) or not s["label"]:
                r.err(at, "needs a label: the call as the code names it")
            kind = s.get("kind", "sync")
            if kind not in MSG_KINDS:
                r.err(at, f"kind {kind!r} is not one of {sorted(MSG_KINDS)}")
            for f in ("sends", "returns"):
                if f in s and not is_text(s[f]):
                    r.err(at, f"{f} must be a string or a list of strings")
            check_links(r, at, s.get("links"))
            if "id" in s:
                if not isinstance(s["id"], str) or not s["id"] or s["id"].isdigit() or "::" in s["id"]:
                    r.err(
                        at,
                        # an error message, not SQL: "select ids" are the ids the page selects by (noqa: S608 below)
                        f"id {s['id']!r} must be a string that is not a number "  # noqa: S608
                        "and holds no '::': select ids are built from it",
                    )
                    continue
                if s["id"] in ids:
                    r.err(at, f"id {s['id']!r} is used twice in this scenario")
                ids.add(s["id"])
            if "refs" in s and not is_str_list(s["refs"]):
                r.err(at, "refs must be a list of strings")
            check_sources(r, at, s.get("sources"), docs)
            if s.get("error") or s.get("lost"):
                found["fails"] = True
            for f in stack:
                f["held"] += 1
            if stack:
                stack[-1]["branch"] += 1
            found["messages"] += 1
            if not ok:
                continue
            if kind == "return":
                if "returns" in s:
                    r.err(at, "a return says what comes back in sends, not returns")
                hit = None
                for w in reversed(waiting):
                    if (w["id"] == s["of"]) if "of" in s else (w["to"] == s["from"] and w["from"] == s["to"]):
                        hit = w
                        break
                if hit is None:
                    if "of" in s:
                        why = "of " + repr(s["of"])
                    else:
                        why = "no earlier call from " + repr(s["to"]) + " to " + repr(s["from"]) + " is unanswered"
                    r.err(at, f"a return with no call waiting for it ({why})")
                else:
                    if hit["to"] != s["from"] or hit["from"] != s["to"]:
                        r.err(
                            at,
                            f"answers {hit['at']}, which went from {hit['from']!r} to {hit['to']!r}: a return runs the "
                            "other way",
                        )
                    waiting.remove(hit)
            else:
                if "of" in s:
                    r.err(at, "only a return has of")
                if s.get("retry") and not s.get("idempotency"):
                    r.warn(
                        at, "is sent again on failure (retry) and has no idempotency: what makes a second copy safe?"
                    )
                mine = millis(s.get("timeout"))
                outer = [w for w in waiting if w["ms"] is not None]
                if mine is not None and outer and mine > outer[-1]["ms"]:
                    r.warn(
                        at,
                        f"waits {s['timeout']}, longer than the {outer[-1]['timeout']} of {outer[-1]['at']} it is made "
                        "inside: the outer call gives up first",
                    )
                if kind == "sync" and "returns" not in s and not s.get("lost") and s["from"] != s["to"]:
                    waiting.append(
                        {
                            "id": s.get("id"),
                            "from": s["from"],
                            "to": s["to"],
                            "at": at,
                            "ms": mine,
                            "timeout": s.get("timeout"),
                            "open": s.get("open"),
                        }
                    )
        else:
            r.err(at, "is not a message (from, to), a frame, a branch (else, and), an end or a note")
    for frame in stack:
        r.err(frame["at"], f"the {frame['kind']} frame is never closed")
    for w in waiting:
        if not w["open"]:
            r.warn(
                w["at"],
                "waits for an answer that is not drawn: add the return, say what comes back in returns, or set open to "
                "the reason",
            )
    if not found["messages"]:
        r.err(where, "has no message")
    return found


def check_design(d: object) -> tuple[Report, dict]:
    r = Report()
    totals = {"messages": 0, "frames": 0, "tx": 0, "failing": 0}
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r, totals
    meta, docs, parts = d.get("meta"), d.get("docs", {}), d.get("participants")
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIND:
        r.err(
            "meta",
            f"kind must be {KIND!r} (it is {meta.get('kind')!r}): a design kit reads it to know what this page is",
        )
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    groups: set[str] = set()
    for i, g in enumerate(d.get("groups", [])):
        if not isinstance(g, dict) or not isinstance(g.get("id"), str) or not isinstance(g.get("label"), str):
            r.err(f"groups[{i}]", "a group needs id and label")
        elif g["id"] in groups:
            r.err(f"groups[{i}]", f"id {g['id']!r} is used twice")
        else:
            groups.add(g["id"])
    if not isinstance(parts, dict) or not parts:
        r.err("participants", "must be a non-empty object")
        return r, totals
    names: dict[str, str] = {}
    for key, p in parts.items():
        if key.startswith("group:") or "::" in key:
            r.err(f"participants.{key}", "a participant id may not start with group: or hold '::'")
        check_participant(r, key, p, groups, docs)
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            if p["name"] in names:
                r.err(f"participants.{key}", f"name {p['name']!r} is also the name of {names[p['name']]}")
            names[p["name"]] = key
    for g in groups:
        if not any(isinstance(p, dict) and p.get("group") == g for p in parts.values()):
            r.warn(f"groups.{g}", "no participant is in it")
    scenarios = d.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        r.err("scenarios", "must be a non-empty list")
        return r, totals
    scen_ids: set[str] = set()
    for i, sc in enumerate(scenarios):
        if isinstance(sc, dict) and isinstance(sc.get("id"), str):
            if sc["id"] in scen_ids:
                r.err(f"scenarios[{i}]", f"id {sc['id']!r} is used twice")
            scen_ids.add(sc["id"])
    diagram = d.get("diagram", {})
    if not isinstance(diagram, dict):
        r.err("diagram", "must be an object")
    else:
        if "start" in diagram and diagram["start"] not in scen_ids:
            r.err("diagram", f"start {diagram['start']!r} is not a scenario")
        if diagram.get("detail", "full") not in DETAILS:
            r.err("diagram", f"detail must be one of {sorted(DETAILS)}")
        for g in diagram.get("fold", []) if isinstance(diagram.get("fold", []), list) else [None]:
            if g not in groups:
                r.err("diagram", f"fold names {g!r}, which is not in groups")
    for i, a in enumerate(d.get("about", []) if isinstance(d.get("about", []), list) else []):
        if not isinstance(a, dict) or not isinstance(a.get("title"), str):
            r.err(f"about[{i}]", "needs a title, and text or items")
    touched: set[str] = set()
    for i, sc in enumerate(scenarios):
        found = check_scenario(r, i, sc, parts, docs, scen_ids, touched)
        totals["messages"] += found["messages"]
        totals["frames"] += found["frames"]
        totals["tx"] += found["tx"]
        totals["failing"] += 1 if found["fails"] else 0
    for key in parts:
        if key not in touched:
            r.warn(f"participants.{key}", "no message of any scenario touches it")
    if not totals["failing"]:
        r.warn(
            "scenarios",
            "none shows a failure path: no scenario of kind failure, no message marked error or lost, no rollback",
        )
    return r, totals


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
    r, totals = check_design(data)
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
        print(
            f"  ok    design: {len(data['participants'])} participants, {len(data['scenarios'])} scenarios "
            f"({totals['failing']} with a failure path), {totals['messages']} messages, {totals['frames']} frames "
            f"of which {totals['tx']} transactions"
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

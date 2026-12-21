"""Check a design-release-pipeline design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (stages, the route's lanes, branches, events,
  pipelines, jobs, gates, artifacts, environments, identities, manual steps, flows, sources) and
  that every id it uses exists, once;
- reports what is wrong in any release pipeline, whatever the project: a pipeline nothing starts,
  a job that needs a job that is not there, a cycle, an artifact used and never made, an
  environment nothing deploys to, anything that looks like a secret value;
- warns about what a person should answer: a deploy with no gate before it, an environment with
  no rollback described, a deploy with nothing checked afterwards or run as no identity, a gate
  nobody is named for, a thing with no source;
- checks the picture, when the design tunes one: every id a stage stands for exists, every icon is
  one the page draws, and warns when a deploy, a gate or an environment is in no stage;
- checks meta.kind is "release-pipeline" and every `links` entry names a known kind of design, so
  a design kit's hub page can frame the file;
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
SETS = ("events", "pipelines", "jobs", "gates", "artifacts", "environments", "identities", "branches")
STATUSES = {"new", "changed", "removed"}
EVENT_KINDS = {"push", "pull_request", "tag", "release", "schedule", "manual", "pipeline", "commit", "other"}
GATE_KINDS = {"check", "review", "approval", "environment", "policy", "manual", "schedule"}
RESULTS = {"pass", "fail", "wait", "skip", "rollback"}
KIND = "release-pipeline"  # meta.kind: what a design kit's hub reads to know which page this is
ICONS = {
    "people",
    "person",
    "pr",
    "branch",
    "pipeline",
    "check",
    "tick",
    "box",
    "tag",
    "rocket",
    "flask",
    "gate",
    "doc",
    "layers",
    "list",
    "undo",
    "cloud",
    "database",
    "globe",
    "clock",
    "shield",
    "code",
    "key",
}
LOGOS: set[str] = set()  # the ids in the design's own `icons`: a product's mark, usable wherever a built-in icon is
ICON_UNSAFE = re.compile(r"<script|<foreignObject|\son[a-z]+\s*=|javascript:", re.IGNORECASE)
ICON_REMOTE = re.compile(r"""(?:href|src)\s*=\s*["'](?!#|data:)""", re.IGNORECASE)
STAGE_KINDS = {"plain", "checks", "steps", "env"}
TONES = {"blue", "purple", "green", "amber", "pink", "red", "grey"}
LINK_KINDS = {"database", "langgraph", "architecture", "request-flow", "flowchart", "release-pipeline"}
NETWORK = re.compile(
    r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|@import|url\(\s*["']?(?:https?:)?//|\bfetch\(|XMLHttpRequest""",
    re.IGNORECASE,
)
PLACEHOLDER = re.compile(r"placeholder(?!=)", re.IGNORECASE)  # not the search boxes' own attribute
# What a secret value looks like: a known key shape, a private key, or a credential word given a
# value. A design names an identity or a secret's name; it never carries the value.
SECRETS = [
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "a cloud access key id"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|glpat|xox[abprs])[-_][A-Za-z0-9_-]{16,}"), "an access token"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}"), "a signed token"),
    (re.compile(r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"), "an API key"),
    (
        re.compile(
            r"(?i)\b(?:password|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)\b[\"'`]?\s*[:=]\s*[\"'`]?"
            r"(?=[^\s\"'`]*\d)(?=[^\s\"'`]*[A-Za-z])[A-Za-z0-9+/_=.-]{16,}"
        ),
        "a credential given a value",
    ),
]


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


def str_list(r: Report, where: str, it: dict, key: str) -> list[str]:
    """The list of strings at it[key], or [] with an error when it is something else."""
    v = it.get(key, [])
    if not is_str_list(v):
        r.err(where, f"{key} must be a list of strings")
        return []
    return v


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
    """links: what this thing is in another design, by that design's kind and the name it writes."""
    if links is None:
        return
    if not isinstance(links, list):
        r.err(where, "links must be a list")
        return
    for i, x in enumerate(links):
        if not isinstance(x, dict) or not isinstance(x.get("name"), str) or not x["name"]:
            r.err(where, f"link {i + 1} needs kind and name")
        elif x.get("kind") not in LINK_KINDS:
            r.err(where, f"link {i + 1}: kind {x.get('kind')!r} is not one of {sorted(LINK_KINDS)}")
        elif "note" in x and not isinstance(x["note"], str):
            r.err(where, f"link {i + 1}: note must be a string")


def check_icons(r: Report, icons: object) -> None:
    """A product's own mark, embedded: svg text or a data: URI, with where it was taken from."""
    LOGOS.clear()
    if icons is None:
        return
    if not isinstance(icons, dict):
        r.err("icons", "must be an object")
        return
    for key, ic in icons.items():
        where = f"icons.{key}"
        if key in ICONS:
            r.err(where, "the id is the name of one of the page's own icons: choose another")
        if not isinstance(ic, dict):
            r.err(where, "must be an object")
            continue
        svg, data = ic.get("svg"), ic.get("data")
        if isinstance(svg, str):
            if not svg.lstrip().startswith("<svg"):
                r.err(where, "svg must be one <svg ...> element")
            if ICON_UNSAFE.search(svg):
                r.err(where, "the svg holds a script, an event handler or a foreignObject: take the owner's plain icon")
            if ICON_REMOTE.search(svg):
                r.err(where, "the svg points at an address outside the file: an icon must be whole in itself")
        elif not (isinstance(data, str) and data.startswith("data:image/")):
            r.err(where, "needs svg (the icon's SVG text) or data (a data:image URI)")
        if not ic.get("source"):
            r.warn(where, "has no source: which icon set or brand page was it taken from, and when?")
        LOGOS.add(key)


def check_lines(r: Report, where: str, lines: object, most: int) -> None:
    """A card's lines: strings, or {text, sub, icon}."""
    if lines is None:
        return
    if not isinstance(lines, list):
        r.err(where, "lines must be a list")
        return
    for i, x in enumerate(lines):
        if isinstance(x, str):
            continue
        if not isinstance(x, dict) or not isinstance(x.get("text"), str):
            r.err(where, f"line {i + 1} must be a string, or an object with text")
        elif "icon" in x and x["icon"] not in ICONS and x["icon"] not in LOGOS:
            r.err(
                where,
                f"line {i + 1}: icon {x['icon']!r} is neither one of the page's icons ({sorted(ICONS)}) nor in the "
                "design's icons",
            )
    if len(lines) > most:
        r.warn(where, f"has {len(lines)} lines; more than {most} no longer reads as a picture")


def check_picture(r: Report, pic: object, kind: dict[str, str], jobs: dict, gates: dict, envs: dict) -> None:
    """The picture: big cards that each stand for things of the design. Nothing in it may be outside the design."""
    if pic is None:
        return
    if not isinstance(pic, dict):
        r.err("picture", "must be an object")
        return
    stages = pic.get("stages", [])
    if not isinstance(stages, list):
        r.err("picture.stages", "must be a list")
        return
    ids: set[str] = set()
    stood: set[str] = set()
    for i, s in enumerate(stages):
        where = f"picture.stages[{i}]"
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not isinstance(s.get("title"), str):
            r.err(where, "a stage needs id and title")
            continue
        where = f"picture.stages.{s['id']}"
        if s["id"] in kind or s["id"] in ids:
            r.err(where, "the id is already used: an id names one thing in the whole design")
        ids.add(s["id"])
        if "kind" in s and s["kind"] not in STAGE_KINDS:
            r.err(where, f"kind {s['kind']!r} is not one of {sorted(STAGE_KINDS)}")
        if "tone" in s and s["tone"] not in TONES:
            r.err(where, f"tone {s['tone']!r} is not one of {sorted(TONES)}")
        if "icon" in s and s["icon"] not in ICONS and s["icon"] not in LOGOS:
            r.err(
                where,
                f"icon {s['icon']!r} is neither one of the page's icons ({sorted(ICONS)}) nor in the design's icons",
            )
        if "col" in s and not isinstance(s["col"], (int, float)):
            r.err(where, "col must be a number")
        stands = s.get("stands", [])
        if not is_str_list(stands):
            r.err(where, "stands must be a list of ids")
            stands = []
        for x in stands:
            if x not in kind:
                r.err(
                    where,
                    f"stands for {x!r}, which is not in the design: nothing may be in the picture that the design does "
                    "not hold",
                )
        stood.update(stands)
        if not stands:
            r.warn(
                where,
                "stands for nothing: which events, pipelines, gates, artifacts or environments is it a picture of?",
            )
        check_lines(r, where, s.get("lines"), 4)
        check_links(r, where, s.get("links"))
    for i, a in enumerate(pic.get("arrows", []) if isinstance(pic.get("arrows", []), list) else []):
        if not isinstance(a, dict) or a.get("from") not in ids or a.get("to") not in ids:
            r.err(f"picture.arrows[{i}]", "from and to must each be a stage's id")
    if stages and not 3 <= len(stages) <= 8:
        r.warn("picture.stages", f"{len(stages)} stages: a picture reads best with six to eight")
    for key in ("branch", "summary", "rollback"):
        card = pic.get(key)
        if card is None:
            continue
        if not isinstance(card, dict):
            r.err(f"picture.{key}", "must be an object")
        else:
            check_lines(
                r, f"picture.{key}", card.get("steps" if key == "summary" else "lines"), 7 if key == "summary" else 5
            )
    per_env = pic.get("environments", {})
    if not isinstance(per_env, dict):
        r.err("picture.environments", "must be an object, environment id to lines")
    else:
        for e, lines in per_env.items():
            if e not in envs:
                r.err("picture.environments", f"{e!r} is not in environments")
            check_lines(r, f"picture.environments.{e}", lines, 4)
    if not stages:
        return
    # What the picture leaves out: a deploy, a gate or an environment that no card stands for.
    for key, j in jobs.items():
        if isinstance(j.get("deploys"), dict) and key not in stood and j.get("pipeline") not in stood:
            r.warn(f"jobs.{key}", "deploys, and no stage of the picture stands for it or its pipeline")
    for key in gates:
        if key not in stood:
            r.warn(f"gates.{key}", "no stage of the picture stands for it")
    for key in envs:
        if key not in stood:
            r.warn(f"environments.{key}", "no stage of the picture stands for it")


def id_list(r: Report, where: str, items: object, what: str) -> set[str]:
    """Check a list of {id, label} and return its ids."""
    ids: set[str] = set()
    if not isinstance(items, list):
        r.err(where, "must be a list")
        return ids
    for i, x in enumerate(items):
        if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not isinstance(x.get("label"), str):
            r.err(f"{where}[{i}]", f"a {what} needs id and label")
        elif x["id"] in ids:
            r.err(f"{where}[{i}]", f"id {x['id']!r} is used twice")
        else:
            ids.add(x["id"])
    return ids


def find_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    """One cycle in a graph of id -> ids it waits for, or None."""
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(n: str) -> list[str] | None:
        state[n] = 1
        stack.append(n)
        for m in graph.get(n, []):
            if state.get(m) == 1:
                return stack[stack.index(m) :] + [m]
            if m in graph and m not in state:
                found = visit(m)
                if found:
                    return found
        stack.pop()
        state[n] = 2
        return None

    for n in graph:
        if n not in state:
            found = visit(n)
            if found:
                return found
    return None


def check_design(d: object) -> Report:  # noqa: C901 - one pass over one document
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta, docs = d.get("meta"), d.get("docs", {})
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIND:
        r.err(
            "meta",
            f"kind must be {KIND!r} (it is {meta.get('kind')!r}): a design kit reads it to know what this page is",
        )
    platform = d.get("platform")
    if not isinstance(platform, dict) or not isinstance(platform.get("name"), str) or not platform["name"]:
        r.err("platform", "needs an object with a name: what runs the pipelines is the design's first fact")
    elif "facts" in platform and not (
        isinstance(platform["facts"], dict) and all(isinstance(v, str) for v in platform["facts"].values())
    ):
        r.err("platform", "facts must be an object of strings")
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    diagram = d.get("diagram", {})
    if not isinstance(diagram, dict):
        r.err("diagram", "must be an object")
    elif diagram.get("detail", "full") not in ("full", "names", "jobs"):
        r.err("diagram", "detail must be names, full or jobs")
    stages = id_list(r, "stages", d.get("stages", []), "stage")
    route = d.get("route", {})
    if not isinstance(route, dict):
        r.err("route", "must be an object with lanes")
        route = {}
    lanes = id_list(r, "route.lanes", route.get("lanes", []), "lane")

    # Every set is an object of objects, and an id names one thing in the whole design.
    sets: dict[str, dict] = {}
    kind: dict[str, str] = {}
    for name in SETS:
        v = d.get(name, {})
        if not isinstance(v, dict):
            r.err(name, "must be an object, id to item")
            v = {}
        sets[name] = {}
        for key, it in v.items():
            where = f"{name}.{key}"
            if not isinstance(it, dict):
                r.err(where, "must be an object")
                continue
            if key in kind:
                r.err(where, f"the id is already used in {kind[key]}: an id names one thing in the whole design")
                continue
            kind[key] = name
            sets[name][key] = it
            if not isinstance(it.get("name"), str) or not it["name"]:
                r.err(where, "needs a name")
            if "status" in it and it["status"] not in STATUSES:
                r.err(where, f"status {it['status']!r} is not one of {sorted(STATUSES)}")
            if "refs" in it and not is_str_list(it["refs"]):
                r.err(where, "refs must be a list of strings")
            if "code" in it and (not isinstance(it["code"], str) or not it["code"]):
                r.err(where, "code must be a string: the name as the code writes it")
            check_sources(r, where, it.get("sources"), docs)
            check_links(r, where, it.get("links"))
    events, pipelines, jobs, gates = sets["events"], sets["pipelines"], sets["jobs"], sets["gates"]
    artifacts, envs, identities, branches = (
        sets["artifacts"],
        sets["environments"],
        sets["identities"],
        sets["branches"],
    )
    for name in ("pipelines", "jobs"):
        if not sets[name]:
            r.err(name, "must be a non-empty object")
    if r.errors and (not pipelines or not jobs):
        return r

    manual = d.get("manual", [])
    if not isinstance(manual, list):
        r.err("manual", "must be a list")
        manual = []
    manual_ids: set[str] = set()
    for i, m in enumerate(manual):
        where = f"manual[{i}]"
        if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not isinstance(m.get("title"), str):
            r.err(where, "a step by hand needs id and title")
            continue
        if m["id"] in kind or m["id"] in manual_ids:
            r.err(where, f"id {m['id']!r} is already used: an id names one thing in the whole design")
        manual_ids.add(m["id"])
        if not m.get("who"):
            r.warn(where, "has no who: which person does it?")
        check_sources(r, where, m.get("sources"), docs)
        check_links(r, where, m.get("links"))

    # Lanes.
    for name in ("events", "pipelines", "environments", "artifacts", "gates"):
        for key, it in sets[name].items():
            if "lane" in it and it["lane"] not in lanes:
                r.err(f"{name}.{key}", f"lane {it['lane']!r} is not in route.lanes")
    if lanes:
        for key, it in envs.items():
            if "lane" not in it:
                r.warn(f"environments.{key}", "has no lane, so the whole route does not draw it")

    # Events.
    for key, e in events.items():
        where = f"events.{key}"
        if e.get("kind") not in EVENT_KINDS:
            r.err(where, f"kind {e.get('kind')!r} is not one of {sorted(EVENT_KINDS)}")
        if "branch" in e and e["branch"] not in branches:
            r.err(where, f"branch {e['branch']!r} is not in branches")
        after = e.get("after", [])
        if not isinstance(after, list):
            r.err(where, "after must be a list")
            after = []
        for a in after:
            aid = a if isinstance(a, str) else a.get("id") if isinstance(a, dict) else None
            if aid not in kind:
                r.err(where, f"after names {aid!r}, which is not in the design")

    # Pipelines and what starts them.
    started: dict[str, bool] = {}
    for key, p in pipelines.items():
        where = f"pipelines.{key}"
        triggers = p.get("triggers", [])
        if not isinstance(triggers, list):
            r.err(where, "triggers must be a list")
            triggers = []
        ok = 0
        for i, t in enumerate(triggers):
            if not isinstance(t, dict) or t.get("event") not in events:
                r.err(
                    where,
                    f"trigger {i + 1} names event {t.get('event') if isinstance(t, dict) else t!r}, which is not in "
                    "events",
                )
                continue
            ok += 1
            if "paths" in t and not is_str_list(t["paths"]):
                r.err(where, f"trigger {i + 1}: paths must be a list of patterns")
            if t.get("filter", "pipeline") not in ("pipeline", "jobs"):
                r.err(where, f"trigger {i + 1}: filter must be pipeline or jobs")
        started[key] = ok > 0
        if not ok:
            r.err(
                where,
                "nothing starts it: every pipeline needs at least one trigger, and its jobs run only when it does",
            )
        if not any(j.get("pipeline") == key for j in jobs.values()):
            r.warn(where, "has no jobs")
        if not p.get("sources"):
            r.warn(where, "has no sources: which file, or which choice, is it there for?")

    # Jobs.
    needs: dict[str, list[str]] = {}
    for key, j in jobs.items():
        where = f"jobs.{key}"
        if j.get("pipeline") not in pipelines:
            r.err(where, f"pipeline {j.get('pipeline')!r} is not in pipelines: nothing would ever start this job")
        if "stage" in j and j["stage"] not in stages:
            r.err(where, f"stage {j['stage']!r} is not in stages")
        needs[key] = []
        for n in str_list(r, where, j, "needs"):
            if n not in jobs:
                r.err(where, f"needs {n!r}, which is not a job")
            elif jobs[n].get("pipeline") != j.get("pipeline"):
                r.err(
                    where,
                    f"needs {n!r}, a job of another pipeline: across pipelines, use a trigger or hand an artifact on",
                )
            else:
                needs[key].append(n)
        for a in str_list(r, where, j, "uses"):
            if a not in artifacts:
                r.err(where, f"uses {a!r}, which is not an artifact")
        for a in str_list(r, where, j, "produces"):
            if a not in artifacts:
                r.err(where, f"produces {a!r}, which is not an artifact")
        if "identity" in j and j["identity"] not in identities:
            r.err(where, f"identity {j['identity']!r} is not in identities")
        if "env" in j and j["env"] not in envs:
            r.err(where, f"env {j['env']!r} is not in environments")
        if "minutes" in j and not isinstance(j["minutes"], (int, float)):
            r.err(where, "minutes must be a number")
        steps = j.get("steps", [])
        if not isinstance(steps, list) or not all(
            isinstance(s, str) or (isinstance(s, dict) and (s.get("name") or s.get("says"))) for s in steps
        ):
            r.err(where, "steps must be a list of strings, or of objects with name or says")
        dep = j.get("deploys")
        if dep is not None:
            if not isinstance(dep, dict):
                r.err(where, "deploys must be an object")
                continue
            for f in ("what", "order", "verify"):
                if f in dep and not is_str_list(dep[f]):
                    r.err(where, f"deploys.{f} must be a list of strings")
            if "env" not in j:
                r.err(where, "deploys, and names no env: where to?")
            if not j.get("identity"):
                r.warn(where, "deploys with no identity: what does it run as, and what may that touch?")
            if not dep.get("verify"):
                r.warn(where, "deploys and says nothing of what is checked afterwards (deploys.verify)")
            elif not dep.get("onFail"):
                r.warn(
                    where, "says what is checked after the deploy, and not what happens when it fails (deploys.onFail)"
                )

    cycle = find_cycle(needs)
    if cycle:
        r.err("jobs", "a cycle: " + " needs ".join(cycle) + ". None of them could ever start")

    # Artifacts.
    for key, a in artifacts.items():
        where = f"artifacts.{key}"
        makers = [k for k, j in jobs.items() if is_str_list(j.get("produces")) and key in j["produces"]]
        users = [k for k, j in jobs.items() if is_str_list(j.get("uses")) and key in j["uses"]]
        deployed = [
            k
            for k, j in jobs.items()
            if isinstance(j.get("deploys"), dict)
            and is_str_list(j["deploys"].get("what"))
            and key in j["deploys"]["what"]
        ]
        if (users or deployed) and not makers and not a.get("from"):
            r.err(
                where, "is used and never produced: name the job that produces it, or say in from where it comes from"
            )
        if makers and not users and not deployed and not a.get("note"):
            r.warn(where, "is produced, and nothing uses or deploys it: say in its note who reads it")
        if not makers and not users and not deployed:
            r.warn(where, "no job produces, uses or deploys it")
        if makers and not a.get("store"):
            r.warn(where, "has no store: where is it kept, and for how long?")

    # Gates.
    guarded: set[str] = set()
    for key, g in gates.items():
        where = f"gates.{key}"
        if g.get("kind") not in GATE_KINDS:
            r.err(where, f"kind {g.get('kind')!r} is not one of {sorted(GATE_KINDS)}")
        guards = str_list(r, where, g, "guards")
        for x in guards:
            if kind.get(x) not in ("events", "jobs", "environments", "branches"):
                r.err(where, f"guards {x!r}, which is not an event, a job, an environment or a branch")
            guarded.add(x)
        for x in str_list(r, where, g, "requires"):
            if x not in jobs:
                r.err(where, f"requires {x!r}, which is not a job")
        if not guards:
            r.warn(where, "guards nothing: what cannot happen until it opens?")
        if not g.get("who") and not g.get("requires"):
            r.warn(where, "names nobody and no job: who, or what, may pass it?")

    # A deploy with nothing in front of it.
    def ancestors(job: str) -> set[str]:
        seen: set[str] = set()
        todo = [job]
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo.extend(needs.get(n, []))
        return seen

    for key, j in jobs.items():
        if not isinstance(j.get("deploys"), dict):
            continue
        behind = ancestors(key)
        trigger_events = [
            t.get("event") for t in pipelines.get(j.get("pipeline"), {}).get("triggers", []) if isinstance(t, dict)
        ]
        env = j.get("env")
        open_events = [e for e in trigger_events if e not in guarded]
        if not (behind & guarded) and env not in guarded and open_events:
            r.warn(
                f"jobs.{key}",
                f"deploys to {env} with no gate before it when started by {', '.join(map(str, open_events))}: is that "
                "meant?",
            )

    # Environments.
    for key, e in envs.items():
        where = f"environments.{key}"
        if not any(j.get("env") == key and isinstance(j.get("deploys"), dict) for j in jobs.values()) and not e.get(
            "deployedBy"
        ):
            r.err(
                where,
                "nothing deploys to it: name the job that does (its env and deploys), or say in deployedBy who deploys "
                "it by hand",
            )
        rb = e.get("rollback")
        if rb is not None and not (isinstance(rb, dict) and all(isinstance(v, str) for v in rb.values())):
            r.err(where, "rollback must be an object of strings")
        elif not rb or not rb.get("code"):
            r.warn(where, "has no rollback described: how does the code go back, and how long does it take?")
        elif not rb.get("data"):
            r.warn(where, "says how the code is rolled back, and nothing of the data (rollback.data)")
        if "promotedFrom" in e and e["promotedFrom"] not in envs:
            r.err(where, f"promotedFrom {e['promotedFrom']!r} is not in environments")
        if "holds" in e and not is_str_list(e["holds"]):
            r.err(where, "holds must be a list of strings")

    # Identities, steps by hand, flows.
    for key, x in identities.items():
        where = f"identities.{key}"
        for f in ("may", "mayNot"):
            if f in x and not is_str_list(x[f]):
                r.err(where, f"{f} must be a list of strings")
        if not any(j.get("identity") == key for j in jobs.values()):
            r.warn(where, "no job runs as it")
        if not x.get("may"):
            r.warn(where, "says nothing of what it may touch (may)")
    for i, m in enumerate(manual):
        if isinstance(m, dict):
            for x in m.get("at", []) if isinstance(m.get("at", []), list) else []:
                if x not in kind:
                    r.err(f"manual[{i}]", f"at names {x!r}, which is not in the design")
    flows = d.get("flows", [])
    if not isinstance(flows, list):
        r.err("flows", "must be a list")
        flows = []
    flow_ids: set[str] = set()
    for i, f in enumerate(flows):
        fw = f"flows[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not isinstance(f.get("title"), str):
            r.err(fw, "a flow needs id and title")
            continue
        if f["id"] in flow_ids:
            r.err(fw, f"id {f['id']!r} is used twice")
        flow_ids.add(f["id"])
        if "view" in f and f["view"] not in pipelines:
            r.err(fw, f"view {f['view']!r} is not a pipeline")
        steps = f.get("steps")
        if not isinstance(steps, list) or not steps:
            r.err(fw, "needs steps")
            continue
        for n, s in enumerate(steps):
            if not isinstance(s, dict) or s.get("at") not in kind:
                r.err(
                    fw, f"step {n + 1} is at {s.get('at') if isinstance(s, dict) else s!r}, which is not in the design"
                )
            elif "result" in s and s["result"] not in RESULTS:
                r.err(fw, f"step {n + 1}: result must be one of {sorted(RESULTS)}")
    check_icons(r, d.get("icons"))
    check_picture(r, d.get("picture"), {**kind, **{m: "manual" for m in manual_ids}}, jobs, gates, envs)
    results = (
        {s.get("result") for f in flows if isinstance(f, dict) for s in f.get("steps", []) if isinstance(s, dict)}
        if flows
        else set()
    )
    if envs and "fail" not in results:
        r.warn("flows", "no flow shows a step that fails: what does a failed check or a failed deploy look like?")
    if envs and "rollback" not in results:
        r.warn("flows", "no flow shows a rollback")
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
    for pattern, what in SECRETS:
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            print(
                f"  ERROR line {line}: looks like {what}; a design names an identity or a secret, and never holds its "
                "value"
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
        n = {k: len(data.get(k, {})) for k in SETS}
        deploys = sum(1 for j in data["jobs"].values() if isinstance(j, dict) and j.get("deploys"))
        print(
            f"  ok    pipeline: {n['pipelines']} pipelines, {n['jobs']} jobs ({deploys} deploy), {n['gates']} gates, "
            f"{n['environments']} environments, {n['artifacts']} artifacts, {n['identities']} identities, "
            f"{n['events']} triggers, {len(data.get('manual', []))} steps by hand, {len(data.get('flows', []))} flows"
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

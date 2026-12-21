"""Check a design-database design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md (entities, fields, relations, indexes, access, flows,
  sources) and that every name it uses exists;
- warns about what is true of any database, whatever the project: an entity with no key, no
  relation, no owner or no source; a reference to a field that is not a key; personal data with
  no lifecycle; a relation whose fields no key or index starts with;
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
KIT_KIND = "database"
KINDS = {"table", "collection", "view", "external"}
STATUSES = {"new", "changed", "removed"}
CARDS = {"N:1", "1:1", "N:M"}
REL_KINDS = {None, "", "logical", "embed"}
OPS = {"read", "insert", "update", "delete"}
ACCESS_OPS = {"read", "write"}
SIDES = {"l", "r"}
COLUMNS = {"all", "keys", "none"}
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


def field_names(entity: dict) -> list[str]:
    return [f["name"] for f in entity.get("fields", []) if isinstance(f, dict) and isinstance(f.get("name"), str)]


def key_sets(entity: dict) -> list[list[str]]:
    """The field lists a lookup can use: the primary key, each unique field, each index."""
    fields = [f for f in entity.get("fields", []) if isinstance(f, dict)]
    sets = [[f["name"] for f in fields if f.get("pk")]]
    sets += [[f["name"]] for f in fields if f.get("unique")]
    sets += [ix["fields"] for ix in entity.get("indexes", []) if isinstance(ix, dict) and is_str_list(ix.get("fields"))]
    return [s for s in sets if s]


def check_entity(r: Report, key: str, e: object, groups: set[str], docs: dict) -> None:
    where = f"entities.{key}"
    if not isinstance(e, dict):
        r.err(where, "must be an object")
        return
    if not isinstance(e.get("name"), str) or not e["name"]:
        r.err(where, "needs a name")
    kind = e.get("kind", "table")
    if kind not in KINDS:
        r.err(where, f"kind {kind!r} is not one of {sorted(KINDS)}")
    if "group" in e and e["group"] not in groups:
        r.err(where, f"group {e['group']!r} is not in groups")
    if "status" in e and e["status"] not in STATUSES:
        r.err(where, f"status {e['status']!r} is not one of {sorted(STATUSES)}")
    for f in ("writers", "readers", "refs"):
        if f in e and not is_str_list(e[f]):
            r.err(where, f"{f} must be a list of strings")
    fields = e.get("fields", [])
    if not isinstance(fields, list):
        r.err(where, "fields must be a list")
        fields = []
    seen: set[str] = set()
    for i, f in enumerate(fields):
        fw = f"{where}.fields[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("name"), str) or not f["name"]:
            r.err(fw, "a field needs a name")
            continue
        fw = f"{where}.{f['name']}"
        if f["name"] in seen:
            r.err(fw, "the name is used twice in this entity")
        seen.add(f["name"])
        if not isinstance(f.get("type"), str) or not f["type"]:
            r.err(fw, "needs a type")
        if "status" in f and f["status"] not in STATUSES:
            r.err(fw, f"status {f['status']!r} is not one of {sorted(STATUSES)}")
        if "enum" in f and not is_str_list(f["enum"]):
            r.err(fw, "enum must be a list of strings")
        if f.get("pk") and f.get("nullable"):
            r.err(fw, "a key field cannot be nullable")
    for i, ix in enumerate(e.get("indexes", []) if isinstance(e.get("indexes", []), list) else []):
        iw = f"{where}.indexes[{i}]"
        if not isinstance(ix, dict) or not is_str_list(ix.get("fields")) or not ix["fields"]:
            r.err(iw, "an index needs fields (a list of field names)")
            continue
        for n in ix["fields"]:
            if n not in seen:
                r.err(iw, f"field {n!r} is not a field of {key}")
        if not ix.get("why"):
            r.warn(iw, "has no why: which query needs it?")
    for i, c in enumerate(e.get("constraints", []) if isinstance(e.get("constraints", []), list) else []):
        if not isinstance(c, str) and not (isinstance(c, dict) and (c.get("rule") or c.get("name"))):
            r.err(f"{where}.constraints[{i}]", "a constraint is a string, or an object with name or rule")
    if "lifecycle" in e and not (
        isinstance(e["lifecycle"], dict) and all(isinstance(v, str) for v in e["lifecycle"].values())
    ):
        r.err(where, "lifecycle must be an object of strings")
    check_sources(r, where, e.get("sources"), docs)
    check_links(r, where, e.get("links"))

    # What is true of any database.
    if kind == "external":
        return
    if not fields:
        r.warn(where, "has no fields")
    elif kind != "view" and not any(isinstance(f, dict) and f.get("pk") for f in fields):
        r.warn(where, "has no key: mark the field or fields that identify a row with pk")
    if not e.get("owner"):
        r.warn(where, "has no owner: which part of the system is the one that writes it?")
    if not e.get("sources"):
        r.warn(where, "has no sources: which requirement, or which choice, is it there for?")
    if any(isinstance(f, dict) and f.get("pii") for f in fields) and not e.get("lifecycle"):
        r.warn(where, "holds personal data and has no lifecycle: how long is it kept, and how does it go?")


def check_relation(r: Report, i: int, rel: object, entities: dict, docs: dict, ids: set[str]) -> None:
    where = f"relations[{i}]"
    if not isinstance(rel, dict):
        r.err(where, "must be an object")
        return
    a, b = rel.get("from"), rel.get("to")
    where = f"relations[{i}] {a} → {b}"
    ok = True
    for end, v in (("from", a), ("to", b)):
        if v not in entities or not isinstance(entities[v], dict):
            r.err(where, f"{end} {v!r} is not in entities")
            ok = False
    if "id" in rel:
        if rel["id"] in ids:
            r.err(where, f"id {rel['id']!r} is used twice")
        ids.add(rel["id"])
    if rel.get("card", "N:1") not in CARDS:
        r.err(where, f"card {rel.get('card')!r} is not one of {sorted(CARDS)}")
    if rel.get("kind") not in REL_KINDS:
        r.err(where, f"kind {rel.get('kind')!r} must be logical, embed or absent")
    for s in ("fromSide", "toSide"):
        if s in rel and rel[s] not in SIDES:
            r.err(where, f"{s} must be l or r: a line leaves and enters a box by its sides")
    if "via" in rel and not (
        isinstance(rel["via"], list) and all(isinstance(p, list) and len(p) == 2 for p in rel["via"])
    ):
        r.err(where, "via must be a list of [x, y] points")
    for f in ("fields", "toFields"):
        if f in rel and not is_str_list(rel[f]):
            r.err(where, f"{f} must be a list of field names")
            ok = False
    check_sources(r, where, rel.get("sources"), docs)
    check_links(r, where, rel.get("links"))
    if not ok:
        return
    src, dst = entities[a], entities[b]
    fields, to_fields = rel.get("fields", []), rel.get("toFields", [])
    for n in fields:
        if n not in field_names(src):
            r.err(where, f"field {n!r} is not a field of {a}")
    for n in to_fields:
        if n not in field_names(dst):
            r.err(where, f"toFields {n!r} is not a field of {b}")
    if to_fields and fields and len(to_fields) != len(fields):
        r.err(where, "fields and toFields must name the same number of fields")
    embedded = rel.get("kind") == "embed"
    if not fields and not embedded and src.get("kind", "table") != "external":
        r.warn(where, "names no fields: which field of the first entity holds the reference?")
    # A reference should land on something that identifies one row.
    if dst.get("kind", "table") != "external" and not embedded and rel.get("card", "N:1") != "N:M":
        target = to_fields or [f["name"] for f in dst.get("fields", []) if isinstance(f, dict) and f.get("pk")]
        if target and sorted(target) not in [sorted(s) for s in key_sets(dst) if s == target or len(s) == len(target)]:
            unique_sets = [sorted([f["name"] for f in dst.get("fields", []) if isinstance(f, dict) and f.get("pk")])]
            unique_sets += [[f["name"]] for f in dst.get("fields", []) if isinstance(f, dict) and f.get("unique")]
            unique_sets += [
                sorted(ix["fields"])
                for ix in dst.get("indexes", [])
                if isinstance(ix, dict) and ix.get("unique") and is_str_list(ix.get("fields"))
            ]
            if sorted(target) not in unique_sets:
                r.warn(where, f"refers to {b}.{', '.join(target)}, which is neither its key nor unique")
    # A lookup from the target back to its referrers wants a key or an index that starts with the fields.
    if (
        fields
        and src.get("kind", "table") in ("table", "collection")
        and not embedded
        and not rel.get("note")
        and dst.get("kind", "table") != "external"
        and not any(s[: len(fields)] == fields or sorted(s[: len(fields)]) == sorted(fields) for s in key_sets(src))
    ):
        r.warn(
            where,
            f"no key or index of {a} starts with {', '.join(fields)}: "
            "say in the relation's note why none is needed, or add one",
        )


def check_design(d: object) -> Report:
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta, docs, entities = d.get("meta"), d.get("docs", {}), d.get("entities")
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIT_KIND:
        r.err("meta", f'kind must be "{KIT_KIND}": it tells a design kit what this file is')
    store = d.get("store")
    if not isinstance(store, dict) or not isinstance(store.get("engine"), str) or not store["engine"]:
        r.err("store", "needs an object with an engine: the database is the design's first decision")
    elif "facts" in store and not (
        isinstance(store["facts"], dict) and all(isinstance(v, str) for v in store["facts"].values())
    ):
        r.err("store", "facts must be an object of strings")
    if not isinstance(docs, dict) or not all(isinstance(v, str) for v in docs.values()):
        r.err("docs", "must be an object of strings")
        docs = {}
    diagram = d.get("diagram", {})
    if not isinstance(diagram, dict):
        r.err("diagram", "must be an object")
    else:
        if diagram.get("direction", "TB") not in ("TB", "LR"):
            r.err("diagram", "direction must be TB or LR")
        if diagram.get("columns", "all") not in COLUMNS:
            r.err("diagram", f"columns must be one of {sorted(COLUMNS)}")
        if diagram.get("layout", "auto") not in ("auto", "manual"):
            r.err("diagram", "layout must be auto or manual")
    groups: set[str] = set()
    for i, g in enumerate(d.get("groups", [])):
        if not isinstance(g, dict) or not isinstance(g.get("id"), str) or not isinstance(g.get("label"), str):
            r.err(f"groups[{i}]", "a group needs id and label")
        elif g["id"] in groups:
            r.err(f"groups[{i}]", f"id {g['id']!r} is used twice")
        else:
            groups.add(g["id"])
    if not isinstance(entities, dict) or not entities:
        r.err("entities", "must be a non-empty object")
        return r
    names: dict[str, str] = {}
    for key, e in entities.items():
        if key.startswith("rel:"):
            r.err(f"entities.{key}", "an entity id may not start with rel:")
        check_entity(r, key, e, groups, docs)
        if isinstance(e, dict) and isinstance(e.get("name"), str):
            if e["name"] in names:
                r.err(f"entities.{key}", f"name {e['name']!r} is also the name of {names[e['name']]}")
            names[e["name"]] = key
    if diagram.get("layout") == "manual" if isinstance(diagram, dict) else False:
        for key, e in entities.items():
            if isinstance(e, dict) and not all(isinstance(e.get(k), (int, float)) for k in ("x", "y")):
                r.err(f"entities.{key}", "a manual layout needs x and y on every entity")
    related: set[str] = set()
    rel_ids: set[str] = set()
    relations = d.get("relations", [])
    if not isinstance(relations, list):
        r.err("relations", "must be a list")
        relations = []
    for i, rel in enumerate(relations):
        check_relation(r, i, rel, entities, docs, rel_ids)
        if isinstance(rel, dict):
            related.update(x for x in (rel.get("from"), rel.get("to")) if isinstance(x, str))
    if len(entities) > 1:
        for key, e in entities.items():
            if key not in related and isinstance(e, dict) and not e.get("alone"):
                r.warn(
                    f"entities.{key}", "no relation names it: if it stands alone on purpose, set alone to the reason"
                )
    seen_ids: set[str] = set()
    for i, a in enumerate(d.get("access", [])):
        aw = f"access[{i}]"
        if not isinstance(a, dict) or not isinstance(a.get("id"), str) or not isinstance(a.get("title"), str):
            r.err(aw, "a query needs id and title")
            continue
        if a["id"] in seen_ids:
            r.err(aw, f"id {a['id']!r} is used twice")
        seen_ids.add(a["id"])
        if not is_str_list(a.get("entities")) or not a["entities"]:
            r.err(aw, "needs entities (a list of entity ids)")
            continue
        for n in a["entities"]:
            if n not in entities:
                r.err(aw, f"entity {n!r} is not in entities")
        if "op" in a and a["op"] not in ACCESS_OPS:
            r.err(aw, f"op must be one of {sorted(ACCESS_OPS)}")
        check_sources(r, aw, a.get("sources"), docs)
    flow_ids: set[str] = set()
    for i, f in enumerate(d.get("flows", [])):
        fw = f"flows[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not isinstance(f.get("title"), str):
            r.err(fw, "a flow needs id and title")
            continue
        if f["id"] in flow_ids:
            r.err(fw, f"id {f['id']!r} is used twice")
        flow_ids.add(f["id"])
        steps = f.get("steps")
        if not isinstance(steps, list) or not steps:
            r.err(fw, "needs steps")
            continue
        for j, s in enumerate(steps):
            if not isinstance(s, dict) or s.get("entity") not in entities:
                r.err(
                    fw,
                    f"step {j + 1} names entity {s.get('entity') if isinstance(s, dict) else s!r}, which is not in "
                    "entities",
                )
            elif "op" in s and s["op"] not in OPS:
                r.err(fw, f"step {j + 1}: op must be one of {sorted(OPS)}")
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
        ents = [e for e in data["entities"].values() if isinstance(e, dict)]
        stored = [e for e in ents if e.get("kind", "table") != "external"]
        n_fields = sum(len(e.get("fields", [])) for e in ents)
        n_indexes = sum(len(e.get("indexes", [])) for e in ents)
        print(
            f"  ok    schema: {len(stored)} stored entities ({len(ents) - len(stored)} outside the database), "
            f"{n_fields} fields, {len(data.get('relations', []))} relations, {n_indexes} indexes, "
            f"{len(data.get('access', []))} queries, {len(data.get('flows', []))} flows"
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

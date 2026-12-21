"""Check a design-ui design file: its design-data JSON block parses and holds together.

Usage:  python3 -I <this skill's folder>/check_design.py DESIGN.html [...]

A checker, not a generator: it reads the file and reports; it never writes. Standard library
only. For each file it:

- finds the one block that starts on its own line with
  <script type="application/json" id="design-data"> and ends at the next line </script>,
  and parses it as JSON;
- checks it against the schema in schema.md: sources, the library and its mapping, principles,
  directions and their tokens (the fixed roles and the product's own, in both themes), fonts and
  each embedded file, components and their examples, screens and their states;
- checks every id it names exists: a screen's principles, a note's principle, a proposal's open
  question (read from the "Open questions" card of the page), the chosen direction, and where
  every data-go in a screen leads;
- warns where a first look would disappoint: the recommended (or chosen) direction showing a font
  that is not embedded with no open question saying why, or embedded in one weight only, no
  component drawn as an example, a screen with several states and nothing to click, two states
  with the same markup, lorem ipsum, a var(--name) nothing defines;
- computes the contrast of the nine pairs every design is checked on and of every declared pair,
  in every direction, light and dark;
- does not render: whether a state's content fits its height is the page's to say (the mark on
  the frame, the banner, window.designOverflows()), not this script's;
- checks the page and its screens load nothing from the network, and that no screen carries a
  script, an event handler or a javascript: address;
- warns when the template's example (Parcel desk) is still in a design
  file.

Exit status: 0 when every file passes (warnings allowed), 1 when any file has an error.
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

OPEN = '<script type="application/json" id="design-data">'
KIT_KIND = "ui"
TOKENS = [
    "background",
    "foreground",
    "card",
    "card-foreground",
    "muted",
    "muted-foreground",
    "primary",
    "primary-foreground",
    "secondary",
    "secondary-foreground",
    "accent",
    "accent-foreground",
    "destructive",
    "destructive-foreground",
    "success",
    "success-foreground",
    "warning",
    "warning-foreground",
    "border",
    "input",
    "ring",
]
# The pairs every design is checked on, declared or not; contrast adds to them, or restates one to change its use
BASE_PAIRS = [
    {"fg": fg, "bg": bg, "use": "body"}
    for fg, bg in [
        ("foreground", "background"),
        ("card-foreground", "card"),
        ("muted-foreground", "background"),
        ("primary-foreground", "primary"),
        ("secondary-foreground", "secondary"),
        ("accent-foreground", "accent"),
        ("destructive-foreground", "destructive"),
        ("success-foreground", "success"),
        ("warning-foreground", "warning"),
    ]
]
# The product's own colour tokens: kebab-case, and never a name the page gives a variable of its own
TOKEN_NAME = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
PAGE_VARS = {
    "radius",
    "space",
    "font-sans",
    "font-display",
    "font-mono",
    "control-h",
    "shadow-sm",
    "shadow-md",
    "row-pad",
    "scrim",
    "frame-h",
}
PAGE_VAR_PREFIXES = ("fs-", "lh-", "fw-")
VAR_USE = re.compile(r"var\(\s*--([A-Za-z0-9_-]+)\s*([,)])")
VAR_DEF = re.compile(r"--([A-Za-z0-9_-]+)\s*:")
FONT_DATA = re.compile(r"data:(?:font/(?:woff2|woff|ttf|otf)|application/(?:font-woff2?|x-font-\w+|octet-stream))")
WEIGHT_RANGE = re.compile(r"^([1-9]\d{0,3}) ([1-9]\d{0,3})$")
SCALE = ["h1", "h2", "h3", "body", "small"]
DEVICES = {"desktop", "tablet", "mobile"}
DENSITIES = {"compact", "comfortable", "spacious"}
FONT_ROLES = {"sans", "display", "mono"}
GENERIC = re.compile(
    r"\b(sans-serif|serif|monospace|system-ui|ui-sans-serif|ui-serif|ui-monospace|cursive|fantasy)\s*$"
)
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
# What makes a browser fetch something: in the page, and in any string of the data
NETWORK = re.compile(
    r"""(?:src|href|srcset|poster|action)\s*=\s*["']?(?:https?:)?//|@import\s+(?:url\()?\s*["']?(?:https?:)?//|url\(\s*["']?(?:https?:)?//|\bfetch\(|XMLHttpRequest|new\s+WebSocket|EventSource\(""",
    re.IGNORECASE,
)
REMOTE_TEXT = re.compile(r"https?://", re.IGNORECASE)
# What a screen's markup and CSS may never hold
UNSAFE = [
    (re.compile(r"<\s*script", re.IGNORECASE), "a <script>"),
    (
        re.compile(r"<\s*(?:iframe|object|embed|frame|base|meta|link|form)\b", re.IGNORECASE),
        "an element that loads or navigates (iframe, object, embed, frame, base, meta, link, form)",
    ),
    (re.compile(r"\son[a-z]+\s*=", re.IGNORECASE), "an inline event handler (on...=)"),
    (re.compile(r"javascript\s*:", re.IGNORECASE), "a javascript: address"),
    (re.compile(r"@import", re.IGNORECASE), "an @import"),
    (re.compile(r"""url\(\s*["']?(?:https?:)?//""", re.IGNORECASE), "a CSS url() outside the page"),
    (
        re.compile(r"""(?:src|href|srcset|poster)\s*=\s*["']?(?:https?:)?//""", re.IGNORECASE),
        "an address outside the page",
    ),
    (re.compile(r"expression\s*\(", re.IGNORECASE), "a CSS expression()"),
]
NOTE = re.compile(r"""data-note\s*=\s*["']?(\d+)""")
GO = re.compile(r"""data-go\s*=\s*["']([^"']*)["']""")
LOREM = re.compile(r"lorem\s+ipsum|dolor\s+sit\s+amet", re.IGNORECASE)
SYSTEM_FONT = re.compile(
    r"^(?:system-ui|ui-sans-serif|ui-serif|ui-monospace|-apple-system|sans-serif|serif|monospace)$", re.IGNORECASE
)
EXAMPLE_WORDS = re.compile(r"Parcel desk", re.IGNORECASE)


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


class Questions(HTMLParser):
    """The ids in the first column of the card whose heading says "Open questions"."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.in_card = 0
        self.title = ""
        self.grab: str | None = None
        self.buf: list[str] = []
        self.cell = 0
        self.in_body = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        cls = (dict(attrs).get("class") or "").split()
        if tag == "article" and "bcard" in cls and not self.in_card:
            self.in_card, self.title = 1, ""
        elif tag == "article" and self.in_card:
            self.in_card += 1
        if not self.in_card:
            return
        if tag == "h3":
            self.grab, self.buf = "h3", []
        elif tag == "tbody":
            self.in_body = True
        elif tag == "tr":
            self.cell = 0
        elif tag == "td" and self.in_body:
            self.cell += 1
            if self.cell == 1:
                self.grab, self.buf = "td", []

    def handle_endtag(self, tag: str) -> None:
        if not self.in_card:
            return
        if tag == "h3" and self.grab == "h3":
            self.title = "".join(self.buf).lower()
            self.grab = None
        elif tag == "td" and self.grab == "td":
            if "open question" in self.title:
                m = re.search(r"[A-Za-z]+-?\d+", "".join(self.buf))
                if m:
                    self.ids.add(m.group(0))
            self.grab = None
        elif tag == "tbody":
            self.in_body = False
        elif tag == "article":
            self.in_card -= 1

    def handle_data(self, data: str) -> None:
        if self.grab:
            self.buf.append(data)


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


def lum(h: str) -> float:
    h = h.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    out = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def ratio(a: str, b: str) -> float:
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def check_source(r: Report, where: str, s: object, docs: dict) -> None:
    if not isinstance(s, dict) or not {"doc", "where", "says"} <= set(s):
        r.err(where, "a source needs doc, where and says")
    elif s["doc"] not in docs:
        r.err(where, f"source names doc {s['doc']!r}, which is not in docs")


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


def check_proposal(r: Report, where: str, el: dict, questions: set[str]) -> None:
    """Anything marked proposed is not in a source: it must be listed in the open questions."""
    if not el.get("proposed"):
        return
    q = el.get("question")
    if not isinstance(q, str) or not q:
        r.err(where, "a proposal needs question: the id of its row in the Open questions card")
    elif q not in questions:
        r.err(where, f"question {q!r} is not a row of the Open questions card")


def check_markup(r: Report, where: str, text: object, what: str) -> None:
    if text is None:
        return
    if not isinstance(text, str):
        r.err(where, f"{what} must be a string")
        return
    for rx, name in UNSAFE:
        if rx.search(text):
            r.err(where, f"{what} has {name}: a screen is a picture, and runs nothing and loads nothing")


def check_font_data(r: Report, where: str, data: object) -> None:
    if not isinstance(data, str) or not data.startswith("data:"):
        r.err(where, "data must be a data: URI (the font file itself, base64), never an address")
    elif not FONT_DATA.match(data):
        r.warn(where, "data is not a font type (font/woff2 is expected)")


def one_weight(f: dict) -> bool:
    """An embedded font that holds a single static weight, so every other weight is synthesised by the browser."""
    files = f.get("files")
    if isinstance(files, list) and files:
        upright = [x for x in files if isinstance(x, dict) and x.get("style", "normal") == "normal"] or [
            x for x in files if isinstance(x, dict)
        ]
        return len({str(x.get("weight")) for x in upright}) == 1 and not any(
            isinstance(x.get("weight"), str) for x in upright
        )
    return bool(f.get("data"))


def check_font(r: Report, where: str, f: object, questions: set[str]) -> None:
    if not isinstance(f, dict) or not isinstance(f.get("family"), str):
        r.err(where, "a font needs family")
        return
    fb = f.get("fallback")
    if fb is not None:
        if not isinstance(fb, dict) or not isinstance(fb.get("why"), str) or not fb["why"]:
            r.err(where, "fallback needs why: what was looked for and why no file can be embedded")
        elif fb.get("question") not in questions:
            r.err(
                where, f"fallback names question {fb.get('question')!r}, which is not a row of the Open questions card"
            )
        if f.get("data") is not None or f.get("files"):
            r.err(where, "an embedded font has no fallback: drop fallback")
    stack = f.get("stack")
    data = f.get("data")
    files = f.get("files")
    if data is not None:
        check_font_data(r, where, data)
    if files is not None:
        if data is not None:
            r.err(where, "both data and files: keep files (one entry per weight), or the single data")
        if not isinstance(files, list) or not files:
            r.err(
                where,
                "files must be a non-empty list of { weight, style, data }: one embedded file per weight and style",
            )
            files = []
        faces: set[tuple[str, str]] = set()
        for i, x in enumerate(files):
            fw = f"{where}.files[{i}]"
            if not isinstance(x, dict):
                r.err(fw, "a font file is an object: { weight, style, data }")
                continue
            w = x.get("weight")
            ok_w = (isinstance(w, int) and not isinstance(w, bool) and 1 <= w <= 1000) or (
                isinstance(w, str)
                and (m := WEIGHT_RANGE.match(w)) is not None
                and int(m.group(1)) < int(m.group(2)) <= 1000
            )
            if not ok_w:
                r.err(
                    fw,
                    f"weight is {w!r}: a number from 1 to 1000 (400, 600, 700), or the range of a variable font as "
                    '"100 900"',
                )
            style = x.get("style", "normal")
            if style not in ("normal", "italic", "oblique"):
                r.err(fw, f"style is {style!r}: normal (the default), italic or oblique")
            if (str(w), str(style)) in faces:
                r.err(fw, f"weight {w} {style} is given twice")
            faces.add((str(w), str(style)))
            if x.get("data") is None:
                r.err(fw, "needs data: the font file itself as a data: URI (in the working folder, file)")
            else:
                check_font_data(r, fw, x["data"])
            if "source" in x and (not isinstance(x["source"], str) or not x["source"]):
                r.err(fw, "source is a string: where this file came from")
    if data is not None or files:
        if not isinstance(f.get("licence"), str) or not f["licence"]:
            r.err(where, "an embedded font needs licence: the terms that allow embedding it")
        sourced = isinstance(f.get("source"), str) and f["source"]
        if not sourced and not (
            files and all(isinstance(x, dict) and isinstance(x.get("source"), str) and x["source"] for x in files)
        ):
            r.err(
                where, "an embedded font needs source: where it comes from (on the font, or on every one of its files)"
            )
    if not isinstance(stack, str) or not stack.strip():
        r.err(where, f"{f['family']} needs stack: the fallback the page uses when the font is not there")
    elif not GENERIC.search(stack.strip().rstrip(";")):
        r.warn(
            where,
            f"the stack for {f['family']} does not end in a generic family (sans-serif, serif, monospace, system-ui)",
        )
    elif data is None and not files and f["family"] not in stack:
        r.warn(where, f"the stack does not name {f['family']} itself")


def check_direction(r: Report, d: object, pairs: list, questions: set[str]) -> str | None:
    if not isinstance(d, dict) or not isinstance(d.get("id"), str):
        r.err("directions", "every direction needs an id")
        return None
    where = f"directions.{d['id']}"
    if not isinstance(d.get("name"), str):
        r.err(where, "needs a name")
    if not d.get("idea"):
        r.warn(where, "no idea: one line that says what this direction is")
    if d.get("proposed") and d["proposed"] is not True and d["proposed"] not in ("light", "dark"):
        r.err(
            where,
            f'proposed is {d["proposed"]!r}: true for the whole direction, or "light" or "dark" for the one theme no '
            "source gives",
        )
    check_proposal(r, where, d, questions)
    for m in ("light", "dark"):
        t = d.get(m)
        if not isinstance(t, dict):
            r.err(where, f"needs {m}: every token for the {m} theme")
            continue
        missing = [k for k in TOKENS if k not in t]
        if missing:
            r.err(f"{where}.{m}", "missing tokens: " + ", ".join(missing))
        for k, v in t.items():
            if not isinstance(v, str) or not HEX.match(v):
                r.err(f"{where}.{m}", f"{k} is {v!r}: write a colour as #rrggbb")
            if k in TOKENS:
                continue
            # One of the product's own tokens
            if not isinstance(k, str) or not TOKEN_NAME.match(k):
                r.err(
                    f"{where}.{m}",
                    f"{k!r} is not a token name: the product's own tokens are kebab-case (success-soft, brand-soft)",
                )
            elif k in PAGE_VARS or k.startswith(PAGE_VAR_PREFIXES):
                r.err(
                    f"{where}.{m}", f"{k!r} is a variable the page sets itself: give the product's token another name"
                )
            other = "dark" if m == "light" else "light"
            if isinstance(d.get(other), dict) and k not in d[other]:
                r.err(
                    f"{where}.{other}",
                    f"missing {k}: one of the product's own tokens is given in both themes ({m} has it)",
                )
            base = k[: -len("-foreground")] if k.endswith("-foreground") else None
            if m == "light" and base in t and not any(p["fg"] == k and p["bg"] == base for p in pairs):
                r.warn(
                    where,
                    f"{k} on {base} is not in contrast: declare the pair, so the text on the product's own colour is "
                    "checked",
                )
        for p in pairs:
            fg, bg = t.get(p["fg"]), t.get(p["bg"])
            if not (isinstance(fg, str) and isinstance(bg, str) and HEX.match(fg) and HEX.match(bg)):
                continue
            c = ratio(fg, bg)
            label = f"{p['fg']} on {p['bg']} ({m}) is {c:.2f}:1"
            if p.get("use", "body") == "body":
                if c < 3:
                    r.err(where, f"{label}: below 3:1, unreadable as body text")
                elif c < 4.5:
                    r.warn(where, f"{label}: below WCAG AA for body text (4.5:1)")
            elif c < 3:
                r.warn(where, f"{label}: below WCAG AA for large text, icons and borders (3:1)")
    fonts = d.get("fonts")
    if not isinstance(fonts, dict) or "sans" not in fonts:
        r.err(where, "needs fonts with at least sans")
    else:
        for role, f in fonts.items():
            if role not in FONT_ROLES:
                r.err(f"{where}.fonts", f"role {role!r} is not one of {sorted(FONT_ROLES)}")
            check_font(r, f"{where}.fonts.{role}", f, questions)
    scale = d.get("scale")
    if not isinstance(scale, list) or not scale:
        r.err(where, "needs scale: the type sizes")
    else:
        names = set()
        for i, s in enumerate(scale):
            if not isinstance(s, dict) or not isinstance(s.get("name"), str) or not isinstance(s.get("size"), str):
                r.err(f"{where}.scale[{i}]", "needs name and size")
                continue
            names.add(s["name"])
        for n in SCALE:
            if n not in names:
                r.warn(f"{where}.scale", f"no step named {n!r}: screens that use .t-{n} fall back to the body size")
    if not isinstance(d.get("radius"), str):
        r.err(where, 'needs radius, as a CSS length ("8px")')
    if "space" in d and not isinstance(d["space"], (int, float)):
        r.err(where, "space must be a number of pixels")
    if d.get("density", "comfortable") not in DENSITIES:
        r.err(where, f"density must be one of {sorted(DENSITIES)}")
    if "shadow" in d and not (isinstance(d["shadow"], dict) and all(isinstance(v, str) for v in d["shadow"].values())):
        r.err(where, "shadow must be an object of CSS box-shadows (sm, md)")
    return d["id"]


def check_vars(r: Report, d: dict, dirs: list) -> None:
    """Every var(--name) in the markup and CSS is a token of every direction, a variable of the page,
    or defined there."""
    texts: list[tuple[str, str]] = [("css", d.get("css"))]
    for c in d.get("components") or []:
        for x in (c.get("examples") or []) if isinstance(c, dict) else []:
            if isinstance(x, dict):
                texts += [(f"components.{c.get('id')}.examples.{x.get('id')}", x.get(k)) for k in ("html", "css")]
    for s in d.get("screens") or []:
        if not isinstance(s, dict):
            continue
        texts.append((f"screens.{s.get('id')}", s.get("css")))
        for st in s.get("states") or []:
            if isinstance(st, dict):
                texts += [(f"screens.{s.get('id')}.states.{st.get('id')}", st.get(k)) for k in ("html", "css")]
    texts = [(w, t) for w, t in texts if isinstance(t, str)]
    local = {n for _, t in texts for n in VAR_DEF.findall(t)}
    themes = [
        (x.get("id"), m, x[m])
        for x in dirs
        if isinstance(x, dict)
        for m in ("light", "dark")
        if isinstance(x.get(m), dict)
    ]
    own_anywhere = {k for _, _, t in themes for k in t if k not in TOKENS}
    seen: set[tuple[str, str]] = set()
    for where, text in texts:
        for name, after in VAR_USE.findall(text):
            if (
                name in TOKENS
                or name in PAGE_VARS
                or name.startswith(PAGE_VAR_PREFIXES)
                or name in local
                or (where, name) in seen
            ):
                continue
            seen.add((where, name))
            if name in own_anywhere:
                without = sorted({str(i) for i, _, t in themes if name not in t})
                if without:
                    r.err(
                        where,
                        f"var(--{name}) is one of the product's own tokens, and direction {', '.join(without)} does "
                        "not give it: "
                        "one markup draws every direction, so every direction gives every token the markup uses",
                    )
            elif after == ")":
                r.warn(
                    where,
                    f"var(--{name}) is no token of the design and no variable of the page: it draws nothing "
                    "(a product's own token goes in light and dark of every direction)",
                )


def check_design(d: object, questions: set[str]) -> Report:
    r = Report()
    if not isinstance(d, dict):
        r.err("design", "the JSON must be an object")
        return r
    meta = d.get("meta")
    if not isinstance(meta, dict) or not isinstance(meta.get("title"), str):
        r.err("meta", "needs an object with a title")
    elif meta.get("kind") != KIT_KIND:
        r.err("meta", f'kind must be "{KIT_KIND}": it tells a design kit what this file is')

    docs = d.get("docs", {})
    if not isinstance(docs, dict):
        r.err("docs", "must be an object")
        docs = {}
    for k, v in docs.items():
        if isinstance(v, str):
            continue
        if not isinstance(v, dict) or not isinstance(v.get("name"), str):
            r.err(f"docs.{k}", "needs a name")
        elif "path" not in v:
            r.warn(f"docs.{k}", "no path: where the source is, so a reader can open it (empty for a conversation)")

    lib = d.get("library")
    if lib is not None:
        if not isinstance(lib, dict) or not isinstance(lib.get("id"), str):
            r.err("library", 'needs id: the component library, or "none"')
        else:
            if "source" in lib:
                check_source(r, "library", lib["source"], docs)
            if "map" in lib and not (
                isinstance(lib["map"], dict)
                and all(isinstance(k, str) and isinstance(v, str) for k, v in lib["map"].items())
            ):
                r.err("library.map", "must be an object from a class on the page to the component that builds it")

    prs = d.get("principles")
    pids: set[str] = set()
    if not isinstance(prs, list) or not prs:
        r.err("principles", "must be a non-empty list: the UX principles the sources state")
        prs = []
    for i, p in enumerate(prs):
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not isinstance(p.get("statement"), str):
            r.err(f"principles[{i}]", "needs id and statement")
            continue
        where = f"principles.{p['id']}"
        if p["id"] in pids:
            r.err(where, "id is used twice")
        pids.add(p["id"])
        if p.get("proposed"):
            check_proposal(r, where, p, questions)
        elif "source" not in p:
            r.err(where, "no source: cite where the principle is stated, or mark it proposed with its open question")
        else:
            check_source(r, where, p["source"], docs)

    declared = d.get("contrast", [])
    if not isinstance(declared, list) or not all(
        isinstance(p, dict) and isinstance(p.get("fg"), str) and isinstance(p.get("bg"), str) for p in declared
    ):
        r.err("contrast", "each pair needs fg and bg, both token names, and use (body or ui)")
        declared = []
    for p in declared:
        if p.get("use", "body") not in ("body", "ui"):
            r.err("contrast", f"use {p.get('use')!r} must be body or ui")
        for side in ("fg", "bg"):
            if p[side] in TOKENS:
                continue
            without = [
                x.get("id")
                for x in d.get("directions") or []
                if isinstance(x, dict)
                and any(isinstance(x.get(m), dict) and p[side] not in x[m] for m in ("light", "dark"))
            ]
            if without:
                r.err(
                    "contrast",
                    f"{p['fg']} on {p['bg']}: {side} {p[side]!r} is not a token of direction "
                    f"{', '.join(str(x) for x in without)}: "
                    "a pair names one of the fixed roles, or one of the product's own tokens that every direction "
                    "gives",
                )
    restated = {(p["fg"], p["bg"]) for p in declared}
    pairs = [p for p in BASE_PAIRS if (p["fg"], p["bg"]) not in restated] + declared

    dirs = d.get("directions")
    dids: set[str] = set()
    if not isinstance(dirs, list) or not dirs:
        r.err("directions", "must be a non-empty list")
        dirs = []
    for dd in dirs:
        did = check_direction(r, dd, pairs, questions)
        if did is None:
            continue
        if did in dids:
            r.err(f"directions.{did}", "id is used twice")
        dids.add(did)
    if len(dirs) == 1:
        r.warn("directions", "only one direction: two or three give the person something to choose between")
    chosen = meta.get("chosen") if isinstance(meta, dict) else None
    if d.get("chosen") is not None:
        if chosen is not None and chosen != d["chosen"]:
            r.err("chosen", "meta.chosen and the top-level chosen differ: keep meta.chosen only")
        else:
            r.warn("chosen", "the top-level chosen is the old place: move it to meta.chosen")
            chosen = d["chosen"]
    if chosen is not None and chosen not in dids:
        r.err("meta.chosen", f"{chosen!r} is not a direction")
    recs = [x for x in dirs if isinstance(x, dict) and x.get("recommended")]
    if len(dirs) > 1 and not recs and chosen is None:
        r.warn("directions", "none is recommended: mark the one you recommend with recommended: true")
    if len(recs) > 1:
        r.err("directions", "more than one direction is recommended")
    shown = next((x for x in dirs if isinstance(x, dict) and x.get("id") == chosen), None) or (
        recs[0] if recs else None
    )
    if isinstance(shown, dict) and isinstance(shown.get("fonts"), dict):
        for role, f in shown["fonts"].items():
            if isinstance(f, dict) and role in ("sans", "display") and one_weight(f):
                r.warn(
                    f"directions.{shown['id']}.fonts.{role}",
                    f"{f.get('family')} is embedded in one weight, so the {'chosen' if chosen else 'recommended'} "
                    "direction shows every other weight synthesised by the browser "
                    "(a faked bold): embed each weight the sources use as files (weight, data), when the project has "
                    "the files and their licence allows",
                )
            if (
                not isinstance(f, dict)
                or f.get("data")
                or f.get("files")
                or SYSTEM_FONT.match(str(f.get("family", "")).strip())
            ):
                continue
            if not (isinstance(f.get("fallback"), dict) and f["fallback"].get("question")):
                r.warn(
                    f"directions.{shown['id']}.fonts.{role}",
                    f"{f.get('family')} is not embedded, so the {'chosen' if chosen else 'recommended'} direction is "
                    "shown in a fallback: "
                    "embed the file when the project has it and its licence allows (data, licence, source), "
                    "or record why not as fallback with its open question",
                )

    cids: set[str] = set()
    n_examples = 0
    for i, c in enumerate(d.get("components", [])):
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or not isinstance(c.get("name"), str):
            r.err(f"components[{i}]", "needs id and name")
            continue
        if not ID.match(c["id"]):
            r.err(f"components[{i}]", f"id {c['id']!r}: letters, digits, - _ . only (it names a folder)")
        where = f"components.{c['id']}"
        if c["id"] in cids:
            r.err(where, "id is used twice")
        cids.add(c["id"])
        if "classes" in c and not is_str_list(c["classes"]):
            r.err(where, "classes must be a list of class names")
        exs = c.get("examples")
        if exs is not None and not isinstance(exs, list):
            r.err(where, "examples must be a list")
            exs = []
        xids: set[str] = set()
        for j, x in enumerate(exs or []):
            xw = f"{where}.examples[{j}]"
            if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not ID.match(x["id"]):
                r.err(xw, "needs an id (letters, digits, - _ .)")
                continue
            if x["id"] in xids:
                r.err(xw, "id is used twice")
            xids.add(x["id"])
            if not isinstance(x.get("label"), str) or not x["label"]:
                r.err(xw, "needs a label: what the example shows")
            if not isinstance(x.get("html"), str) or not x["html"].strip():
                r.err(xw, "needs html: the component drawn")
            check_markup(r, xw, x.get("html"), "its markup")
            check_markup(r, xw, x.get("css"), "its CSS")
            if GO.search(x.get("html") or ""):
                r.warn(xw, "data-go does nothing in a component example: keep it for screens")
            n_examples += 1
        for f in ("rules", "do", "dont", "principles"):
            if f in c and not is_str_list(c[f]):
                r.err(where, f"{f} must be a list of strings")
        for pid in c.get("principles", []) or []:
            if pid not in pids:
                r.err(where, f"principle {pid!r} is not in principles")
        check_proposal(r, where, c, questions)
    if d.get("components") and not n_examples:
        r.warn(
            "components",
            "no component has examples: draw the product's own recurring parts, with their states, in examples",
        )
    rules = d.get("rules", {})
    if not isinstance(rules, dict) or not all(is_str_list(rules.get(k, [])) for k in ("do", "dont")):
        r.err("rules", "must be { do: [...], dont: [...] }")

    check_markup(r, "css", d.get("css"), "the shared CSS")

    screens = d.get("screens")
    sids: set[str] = set()
    names: set[str] = set()
    if not isinstance(screens, list) or not screens:
        r.err("screens", "must be a non-empty list")
        screens = []
    for i, s in enumerate(screens):
        if not isinstance(s, dict) or not isinstance(s.get("id"), str):
            r.err(f"screens[{i}]", "needs an id")
            continue
        where = f"screens.{s['id']}"
        if not ID.match(s["id"]):
            r.err(where, "id: letters, digits, - _ . only (it names a folder and a data-go target)")
        if s["id"] in sids:
            r.err(where, "id is used twice")
        sids.add(s["id"])
        name = s.get("name")
        if not isinstance(name, str) or not name:
            r.err(where, "needs name: the screen's name as the code will write it")
        elif name in names:
            r.err(where, f"name {name!r} is used twice")
        else:
            names.add(name)
        if not isinstance(s.get("title"), str):
            r.err(where, "needs a title")
        if s.get("device", "desktop") not in DEVICES:
            r.err(where, f"device must be one of {sorted(DEVICES)}")
        cited = s.get("principles")
        if not is_str_list(cited) or not cited:
            r.err(where, "cites no principle: say which principles the screen shows")
            cited = []
        for pid in cited:
            if pid not in pids:
                r.err(where, f"principle {pid!r} is not in principles")
        check_proposal(r, where, s, questions)
        check_markup(r, where, s.get("css"), "its CSS")
        check_links(r, where, s.get("links"))
        states = s.get("states")
        if not isinstance(states, list) or not states:
            r.err(where, "needs states: at least the default one")
            states = []
        elif len(states) < 2:
            r.warn(where, "only one state: draw the empty, loading or error state too")
        stids: set[str] = set()
        used_notes: set[int] = set()
        for j, st in enumerate(states):
            if not isinstance(st, dict) or not isinstance(st.get("id"), str) or not ID.match(st["id"]):
                r.err(f"{where}.states[{j}]", "needs an id (letters, digits, - _ .)")
                continue
            sw = f"{where}.states.{st['id']}"
            if st["id"] in stids:
                r.err(sw, "id is used twice")
            stids.add(st["id"])
            if not isinstance(st.get("html"), str) or not st["html"].strip():
                r.err(sw, "needs html: the screen in this state")
            check_markup(r, sw, st.get("html"), "its markup")
            check_markup(r, sw, st.get("css"), "its CSS")
            if "route" in st and not isinstance(st["route"], str):
                r.err(sw, "route is a string: the address this state shows")
            if "height" in st and not (
                isinstance(st["height"], int) and not isinstance(st["height"], bool) and 200 <= st["height"] <= 4000
            ):
                r.err(sw, "height is a whole number of pixels, 200 to 4000")
            check_proposal(r, sw, st, questions)
            used_notes |= {int(n) for n in NOTE.findall(st.get("html") or "")}
            if LOREM.search(st.get("html") or ""):
                r.warn(sw, "lorem ipsum: write the product's own words, from the sources")
        nums: set[int] = set()
        for k, n in enumerate(s.get("notes", []) or []):
            nw = f"{where}.notes[{k}]"
            if not isinstance(n, dict) or not isinstance(n.get("n"), int) or not isinstance(n.get("says"), str):
                r.err(nw, "a note needs n (a number) and says")
                continue
            nums.add(n["n"])
            if "principle" in n and n["principle"] not in pids:
                r.err(nw, f"principle {n['principle']!r} is not in principles")
            elif "principle" in n and n["principle"] not in cited:
                r.warn(nw, f"principle {n['principle']} is not among the screen's principles")
            if n["n"] not in used_notes:
                r.warn(nw, f'note {n["n"]} is on no element: put data-note="{n["n"]}" on what it points at')
        for n in sorted(used_notes - nums):
            r.warn(where, f'data-note="{n}" in the markup has no note in notes')
        seen: dict[str, str] = {}
        for st in states:
            if isinstance(st, dict) and isinstance(st.get("html"), str):
                key = re.sub(r"\s+", " ", st["html"]).strip()
                if key in seen:
                    r.warn(
                        f"{where}.states.{st.get('id')}",
                        f"the same markup as state {seen[key]}: a state must look different",
                    )
                seen.setdefault(key, str(st.get("id")))
    check_vars(r, d, dirs)
    # Where every data-go leads, and whether each screen can be clicked through
    known = {
        s["id"]: {st["id"] for st in s.get("states") or [] if isinstance(st, dict) and isinstance(st.get("id"), str)}
        for s in screens
        if isinstance(s, dict) and isinstance(s.get("id"), str)
    }
    for s in screens:
        if not isinstance(s, dict) or s.get("id") not in known:
            continue
        gos = 0
        for st in s.get("states") or []:
            if not isinstance(st, dict):
                continue
            for g in GO.findall(st.get("html") or ""):
                gos += 1
                sid, _, stid = g.rpartition(":")
                sid = sid or s["id"]
                if sid not in known:
                    r.err(f"screens.{s['id']}.states.{st.get('id')}", f'data-go="{g}": there is no screen {sid!r}')
                elif stid not in known[sid]:
                    r.err(
                        f"screens.{s['id']}.states.{st.get('id')}", f'data-go="{g}": screen {sid} has no state {stid!r}'
                    )
        if len(known[s["id"]]) > 1 and not gos:
            r.warn(
                f"screens.{s['id']}",
                'nothing in it can be clicked: put data-go="<state id>" on what leads to its other states (the main '
                "path)",
            )
    return r


def remote_strings(r: Report, obj: object, path: str = "") -> None:
    """Any address outside the page in the data: an error where a browser would load it, else a warning."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            remote_strings(r, v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            remote_strings(r, v, f"{path}[{i}]")
    elif isinstance(obj, str) and REMOTE_TEXT.search(obj):
        if path.endswith((".source", ".licence", ".says", ".path")):
            return
        if path.endswith(".data"):
            r.err(path, "a font is embedded as a data: URI, never fetched from an address")
        else:
            r.warn(path, "names an address outside the page: nothing may be loaded from it")


# A rule that styles a bare element under .ui (`.ui button`, `.ui a`) has the weight of a class and
# an element, so it beats a component's one-class colour (`.btn-primary`): the button then takes
# the colour of whatever it sits in. Resets go inside :where(), which adds no weight.
ELEMENT_RESET = re.compile(r"(?<![\w-])\.ui\s+(?:a|button|input|textarea|select|label|span|div|p|svg)\b")
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def resets_that_win(text: str) -> list[tuple[int, str]]:
    """(line, selector) of each rule that colours an element under .ui with weight, outside :where()."""
    # Comments blanked out, kept the same length so line numbers still match the file.
    css = re.sub(r"/\*.*?\*/", lambda c: re.sub(r"[^\n]", " ", c.group(0)), text, flags=re.S)
    found = []
    for m in RULE.finditer(css):
        selectors, body = m.group(1), m.group(2)
        if not re.search(r"(?:^|;)\s*(?:color|background(?:-color)?)\s*:", body):
            continue
        for sel in re.sub(r":where\([^)]*\)", "", selectors.replace("\\n", " ")).split(","):
            sel = sel.strip()
            if ELEMENT_RESET.search(sel):
                found.append((text.count("\n", 0, m.start()) + 1, sel[-80:]))
    return found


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
    for line, sel in resets_that_win(text):
        print(
            f"  ERROR line {line}: `{sel}` sets a colour with more weight than a component's class (.btn-primary "
            "loses to it, and the button takes its container's colour): put the selector inside :where()"
        )
        ok = False
    qp = Questions()
    qp.feed(text)
    r = check_design(data, qp.ids)
    remote_strings(r, data)
    if path.name != "template.html":
        lines = sorted({text.count("\n", 0, m.start()) + 1 for m in EXAMPLE_WORDS.finditer(text)})
        if lines:
            r.warn(
                "file",
                f"the template's example (Parcel desk) is still on line {', '.join(str(n) for n in lines[:8])}: "
                "replace all of it",
            )
    for w in r.warnings:
        print(f"  warn  {w}")
    for e in r.errors:
        print(f"  ERROR {e}")
    if not r.errors:
        screens = data.get("screens", [])
        n_states = sum(len(s.get("states", [])) for s in screens)
        print(
            f"  ok    schema: {len(data.get('directions', []))} directions, {len(data.get('principles', []))} "
            "principles, "
            f"{len(screens)} screens, {n_states} states, {len(data.get('components', []))} component rules "
            f"({sum(len(c.get('examples') or []) for c in data.get('components', []) if isinstance(c, dict))} "
            "examples), "
            f"{sum(len(GO.findall(st.get('html') or '')) for s in screens for st in s.get('states', []))} "
            f"click-throughs, {len(qp.ids)} open questions"
        )
        print(
            "  ok    contrast: every checked pair meets its minimum in every direction, light and dark"
            if not any("WCAG" in w for w in r.warnings)
            else "  ok    contrast: no pair below 3:1 for body text (see the warnings)"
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

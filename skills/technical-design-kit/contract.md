# The kit contract, version 1

What a design page does so that a technical design kit can show it, link it and cross-check it.
A page that follows it works exactly the same opened alone. `design-database` is the reference:
its `template.html` (the block headed "In a design kit" at the end of its script), its
`check_design.py` and the last section of its `schema.md`.

## 1. Say what it is

`meta.kind` in the design-data JSON is required and fixed per skill: `architecture`, `database`,
`langgraph`, `request-flow` (formerly `sequence`, still read), `flowchart`, `release-pipeline`. The skill's checker reports an error
when it is missing or different, and the template's placeholder carries it.

## 2. Own names, and write them as the code does

Each kind is the source of some names: a database design of its tables, an architecture design of
its services and stores, an agent graph of its nodes and tools, a release pipeline of its jobs and
environments. Those names are written exactly as the code writes them, in a field of their own,
never only as a display title. Another design refers to the thing by that exact name.

## 3. Link out

Any selectable element may carry `links`: a list of
`{ "kind": "<the other design's kind>", "name": "<the name as that design writes it>", "note": "<optional>" }`.
The detail panel lists them under "In other designs". Inside a kit each is a button that asks the
hub to open that design at that thing; alone, each is a plain chip. The skill's checker checks
their shape; the kit's builder checks that each one lands.

A design need not link everything. The builder also finds an owned name written in backticks, or
standing as a whole value, in another design, and lists it as a mention.

## 4. Be selectable from outside

Every selectable element has a select id, stable and unique in the file; where a file holds
several diagrams the id names the diagram too (`<view>|<node>`, `<scenario>::<message>`).

- `kitSelect(id)` selects that element, switching view if it must, and does nothing for an id it
  does not know.
- `#select=<id>` in the address does the same on load and when the address changes.

## 5. Talk to the hub

Messages are plain objects sent with `postMessage`. A page sends only when it is framed.

| From | `source` | `type` | Fields | When |
| --- | --- | --- | --- | --- |
| Page | `design-kit-page` | `ready` | `kind`, `title` | Once, after the first render |
| Page | `design-kit-page` | `selected` | `id`, `name` (each may be null) | Whenever the reader's selection changes |
| Page | `design-kit-page` | `open` | `kind`, `name` | The reader pressed an "In other designs" button |
| Hub | `design-kit-hub` | `theme` | `theme`: `auto`, `light` or `dark` | After `ready`, and when the reader changes it |
| Hub | `design-kit-hub` | `select` | `id` | To show one element |

```js
var KIT = window.parent !== window;
function kitSay(msg) { if (KIT) { msg.source = "design-kit-page"; window.parent.postMessage(msg, "*"); } }
window.addEventListener("message", function (ev) {
  var m = ev.data;
  if (!m || m.source !== "design-kit-hub") return;
  if (m.type === "theme") setTheme(m.theme, true);
  if (m.type === "select") kitSelect(String(m.id));
});
function fromHash() { var m = /[#&]select=([^&]+)/.exec(location.hash); if (m) kitSelect(decodeURIComponent(m[1])); }
window.addEventListener("hashchange", fromHash);
if (KIT) document.body.classList.add("in-kit");
// after the first render:
fromHash();
kitSay({ type: "ready", kind: META.kind, title: META.title });
```

A page acts on nothing else a message says, and a message never carries the design's content.

## 6. Leave the theme to the hub

`setTheme(theme, fromHub)` does not save the choice when the hub sets it, and
`body.in-kit #theme { display: none; }` hides the page's own switch. The palette and its CSS
variable names are the family's: `design-database/template.html` holds them.

## 7. Tell the builder how to read it

The skill's `schema.md` ends with a section "In a design kit" that states: the kind; the names the
design owns, each with the JSON path to the name and to its select id, and what type of thing it
is; what can be selected and how its select id is formed; and what to count for the design's
numbers. The reader for that kind in `build_kit.py` is written from that section.

## The plain-HTML cards

The hub gathers two cards from every design by their headings: one whose `h3` contains
"Open questions", and one whose `h3` contains "Differences found". Each is an
`<article class="bcard">` with a table; the hub lists its body rows.

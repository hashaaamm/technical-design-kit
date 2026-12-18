# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the diagram, the view switcher, the breadcrumbs
and the detail panel; nothing else in the file needs changing. `check_design.py` checks everything
below.

Text in any string is escaped when drawn; `` `backticks` `` become code. Never write `</` in the
JSON: write `<\/` instead (JSON allows it), or the browser ends the block early.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `start` | view id | The view shown first. Default: the first view |
| `views` | list of views | One diagram each; a view with a `label` gets a button in the switcher |
| `items` | `{ "<itemId>": item }` | What each box is: the detail panel. A node finds its item by `item`, else by its own `id` |
| `flows` | list of flows | Paths through one view, listed in that view's overview; selecting one lights its path |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"langgraph"` | Required, always this value: it tells a design kit what this file is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |
| `legend` | `{ "<kind>": "label" }` | Optional: renames a kind in the legend |

## Views

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique; not starting with `agent:` (kept for the agents' inside views) |
| `label` | string | The switcher button. Leave it out for a view reached only by Open |
| `parent` | view id | The view above it in the breadcrumbs |
| `title`, `sub` | strings | The canvas heading and its one-paragraph explanation |
| `layout` | `"auto"` (default) or `"manual"` | `auto` places the nodes itself; `manual` uses each node's `x`, `y` |
| `direction` | `"TB"` (default) or `"LR"` | Auto layout only: top to bottom, or left to right |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | The panel's overview when nothing is selected |
| `note` | string | A line under every detail in this view, such as a running example |
| `groups` | list | A dashed box with a label: `{ "label", "nodes": [ids] }` draws it around those nodes; `{ "label", "x", "y", "w", "h" }` places it by hand |
| `nodes` | list of nodes | The boxes |
| `edges` | list of edges | The arrows |

Every view also gets one inside view per agent item, built by the page (below): it needs no entry
in `views`.

### Nodes

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique in the view; no `::` |
| `kind` | one of the kinds below | Colour and style of the box |
| `kicker` | string | The small upper-case line: "Node · every message", "Sub-agent", "Interrupt" |
| `title` | string | The box's name. Default: the item's title |
| `sub` | string | One short line under the title |
| `item` | item id | The item it shows. Default: the node's `id`. Several nodes may show one item |
| `open` | view id, `"agent"` or `"agent:<itemId>"` | Marks the box Open ›; double-click or the panel's button goes there. A node whose item has `agent: true` opens its inside view without this |
| `tools` | `true` | Draws the item's tools as a stack below the box |
| `rank`, `order` | numbers | Auto layout hints: the row (or column) at least, and the place in it |
| `x`, `y`, `w`, `h` | numbers | Manual layout: the centre and size. `w` and `h` also work in auto layout |

A `plain` node with no `kicker` and no `sub` is drawn as a pill, for an entry or end marker.

Kinds:

| Kind | Legend | For |
| --- | --- | --- |
| `plain` | Input or client | An entry, an end, a caller |
| `agent` | Agent | A model that chooses tools; a sub-agent |
| `llm` | Model call | One model call with no tools (structured output) |
| `tool` | Tool | A tool, outside an agent's stack |
| `py` | Code step | Plain code: a router function, a check, a save (dashed) |
| `human` | Human in the loop | An interrupt that waits for a person (dotted) |
| `io` | Input and output | Data handed between steps; the end of a run |
| `prompt` | Prompt brief | A prompt, as a box |
| `exit` | Exit | A way out of the graph: a handoff, an escalation |
| `svc` | Service or store | A model provider, a database, the checkpointer, the state |

### Edges

| Key | Shape | Meaning |
| --- | --- | --- |
| `from`, `to` | node ids | Both in this view |
| `label` | string | The condition or what is handed over; short |
| `kind` | absent, `"cond"` or `"exit"` | `cond`: a conditional edge (dotted). `exit`: leaves the graph (red, dashed) |
| `both` | `true` | Arrowheads at both ends: a call and its return drawn as one line |
| `fromSide`, `toSide` | `t`, `b`, `l`, `r` | Fix the sides; the path is then an elbow between them |
| `fromOffset`, `toOffset` | numbers | With fixed sides: move the end along the side |
| `via` | list of `[x, y]` | With fixed sides: the exact corners |
| `labelAt` | `[x, y]` | Where the label sits |

Without fixed sides, the page picks the route that crosses the fewest boxes, runs an edge and its
reverse side by side, and spreads the edges that meet one side of a box. When an auto route looks
wrong, fix that edge's sides (and `via`), or lay the view out by hand.

## Items

One shape for every box; each key is drawn only when present, in this order.

| Key | Shape | Drawn as |
| --- | --- | --- |
| `title` | string | Required: the panel heading |
| `chip` | string | The label of the coloured chip ("Sub-agent", "Interrupt"). Default: from the kind |
| `kind` | a kind | The chip's colour. Default: the node's kind |
| `refs` | list of strings | Requirement ids, as small chips |
| `oneLine` | string | A bold one-liner under the heading |
| `desc` | string | The description. Also shown in the overview's list of agents |
| `plain` | string | "What it does": each sentence becomes a bullet |
| `example` | string | An example box |
| `facts` | `{ "Label": "value" }` | A two-column list: Model, Writes, Tools, ... |
| `in`, `out` | lists of strings | An Input and Output box. For an agent: what it sees and what it returns |
| `runs` | `{ "items": [...], "code", "note" }` | "How it runs": steps, a code sketch, a note |
| `list`, `listTitle` | list of strings, string | A list under that heading (default "Detail") |
| `table` | `{ "title", "head": [...], "rows": [[...]] }` | A table; the first column bold |
| `code`, `codeTitle` | strings | A code block under that heading (default "Example") |
| `agent` | `true` | An agent: it has an inside view, and is listed in the overview |
| `tools` | list of tools | The tool list; each opens the tool's detail |
| `noTools` | string | Why an agent or node has no tools |
| `prompt` | `{ "file", "role", "must": [...], "not": [...], "note", "sources" }` | The prompt brief: role, must, must not |
| `sources` | list of `{ "doc", "where", "says" }` | "Why it exists and where it comes from"; `doc` is a key of `docs` |
| `links` | list of `{ "kind", "name", "note" }` | This item in other designs of a kit (below) |
| `note` | string | A small note at the end |

### Tools

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique in its item |
| `name` | string | The tool's name, in code font |
| `does` | string | One line |
| `by` | string | What backs it, `"System → what"`; the part after the last `→` is the box's sub-line |
| `more` | string | The detail paragraph |
| `in`, `out` | lists of strings | Its input and output |
| `agent` | item id | The tool runs that agent (a sub-agent called as a tool): the panel offers to open it |
| `sources` | list | As for items |

### The inside view of an agent

For every item with `agent: true`, the page builds the view `agent:<itemId>`: its prompt brief
(from `prompt`), what it sees (`in`), the agent, what it returns (`out`), and one box per tool.
The switcher's last button shows the agent opened last.

## Flows

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the name shown in the overview |
| `view` | view id | The view it runs through (not an inside view) |
| `example` | string | The input that starts it |
| `steps` | list of `{ "node", "says" }` | In order; `node` is a node id in that view, and may repeat |
| `note` | string | A closing note: model calls, latency, what it shows |

Selecting a flow lights its nodes and the edges between consecutive steps (an edge drawn with
`both` counts in either direction), and lists the steps; each step selects its node.

## In a design kit

A technical design kit (the `technical-design-kit` skill) shows several design files on one screen and links what they
share by name. This page works the same opened alone.

- **Kind:** `meta.kind` is `"langgraph"`.
- **Names it owns:** every item's `title` (`items.<id>.title`), as an `agent` when the item has
  `agent: true` and a `node` otherwise; and every tool's `name` (`items.<id>.tools[].name`), as a
  `tool`.
- **What can be selected:** a node of a view, by `<view id>|<node id>`. An agent's inside view is
  `agent:<item id>`.
- **Links out:** `links` on an item names the same thing in another design:
  `{ "kind": "<that design's kind>", "name": "<the name as that design writes it>", "note" }`,
  for example the table a store node stands for. The panel lists them under "In other designs";
  inside a kit each is a button that opens that design at that thing.
- **Numbers:** `views`, the nodes of every view, the items with `agent: true`, their `tools`, and
  `flows`.
- **The address:** `#select=<select id>` opens the page with that node selected.
- **Messages:** the page tells the hub when it is ready and what the reader selected, and takes
  the theme and a selection from it. Outside a frame it sends nothing.

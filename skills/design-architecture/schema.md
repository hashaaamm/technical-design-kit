# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the diagram, the switchers, the
detail panel and the "at a glance" table; nothing else in the file needs changing.
`check_design.py` checks everything below.

Text in any string is escaped when drawn; `` `backticks` `` become code. Never write `</` in the
JSON: write `<\/` instead (JSON allows it), or the browser ends the block early. An icon's SVG
text always holds `</svg>`, so it always needs this.

The words are the same for every kind of system. A **node** is a part: a person, a client, a
service, a function, a queue, a store, a pipeline, another organisation's system. A **boundary**
is a box that holds parts or other boundaries: an account, a region, a network, a zone, an
environment, a cluster, or a plain group. An **edge** is a connection from the part that starts
it to the part that receives it. A **view** is one picture: a chosen set of parts. A **flow** is
a numbered path across a picture.

The design is one model. Every view draws from the same `nodes`, `boundaries` and `edges`, so a
part is described once and looks the same wherever it appears.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `start` | view id | The view shown first. Default: the Picture (`"picture"`) |
| `diagram` | object | How the diagram is drawn (below). Optional |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | Extra blocks in every view's overview: what holds for the whole system |
| `environments` | list of `{ "id", "label" }` | Test, staging, production, ... Gives the page an environment switch. Optional |
| `icons` | `{ "<iconId>": icon }` | Vendors' own icons, embedded (below). Optional |
| `boundaries` | `{ "<boundaryId>": boundary }` | Every box that holds others |
| `nodes` | `{ "<nodeId>": node }` | Every part, and its detail panel |
| `edges` | list of edges | Every line |
| `views` | list of views | One detailed diagram each, with a button in the switcher. Without any, one view draws everything |
| `picture` | object | Tunes the Picture, the poster the page opens on (below). Optional: without it the page derives one |
| `flows` | list of flows | Numbered steps across a picture; selecting one lights its path |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"architecture"` | Required, and always this: it tells a design kit what this file is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, As built, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |

## `diagram`

| Key | Shape | Meaning |
| --- | --- | --- |
| `direction` | `"LR"` (default) or `"TB"` | The way a call runs at the top level. The direction turns at each level of nesting, so a deep picture grows both ways |
| `labels` | `"protocol"` (default), `"auth"`, `"words"`, `"none"` | What the lines say when the page opens: each edge's `protocol`, its `auth`, its `label`, or nothing |

## `icons`

A part with no icon is drawn with the page's neutral glyph for its kind. To show a service's or a
tool's real logo, the design carries the icon itself: the page loads nothing from the network.
The skill's workflow says where icons come from and under which terms (SKILL.md, "Icons").

| Key | Shape | Meaning |
| --- | --- | --- |
| `svg` | string | The icon's SVG source, exactly as its owner published it: one `<svg ...>...<\/svg>` element |
| `data` | string | Instead of `svg`: a `data:image/png;base64,...` (or `image/svg+xml`, `image/webp`) URI, for an icon published only as a bitmap |
| `name` | string | The name the page lists it under: the service's or tool's own name |
| `source` | string | Where it was taken from and when: the icon set or brand page, its version or date. Shown in the page's icon list |

The page draws an icon as an image on a white tile, in both themes, and never recolours,
crops or redraws it. An image cannot run script or load anything; the checker still refuses an
icon that holds a script, an event handler or an address outside the file.

## Boundaries

| Key | Shape | Meaning |
| --- | --- | --- |
| `label` | string | Required: the name on the box |
| `kind` | `org`, `account`, `region`, `network`, `zone`, `environment`, `cluster`, `group` (default) | Its colour and outline. `account` is also a subscription, a project or a tenant; `zone` is also a subnet or a namespace |
| `in` | boundary id | The boundary it sits inside. Absent: it is at the top |
| `trust` | `true` | A trust boundary: a caller is identified to cross it. Drawn with a red dashed outline; the panel lists what crosses it |
| `note` | string | A few words beside the name: "no route in from the internet" |
| `desc` | string | The paragraph in its panel |
| `facts` | `{ "Label": "value" }` | A two-column list in its panel: address range, provider, ... |
| `icon` | icon id | An icon for it, shown in its panel and when it is folded |
| `sources` | list | As for nodes |

## Nodes

| Key | Shape | Meaning |
| --- | --- | --- |
| `name` | string | Required: the name on the box, as the team says it |
| `code` | string | The exact name the code uses for it: a service's name, a resource's address, a bucket's or a queue's name. Other designs link to the part by this name |
| `kind` | one of the kinds below | The neutral glyph and the colour. Default `other` |
| `tech` | string | The line under the name: the product, version and size |
| `icon` | icon id | Its vendor's icon, in place of the neutral glyph |
| `noIcon` | string | Why a part that names a technology (`tech`) shows the neutral glyph: no product decided, the team's own code, the owner's terms do not allow it. Answers the checker's warning |
| `in` | boundary id | Where it runs: the innermost boundary that holds it |
| `oneLine` | string | What it is for, in one line. Also the "at a glance" table |
| `desc` | string | The paragraph under it |
| `owner` | string | The team or person answerable for it. For another organisation's system: that organisation, and who holds the relationship |
| `facts` | `{ "Label": "value" }` | Anything else worth a row: size, scaling, address, version |
| `holds` | string, or list of strings | For a store: what data it holds, and which of it is personal |
| `interface` | string, or list of strings | What it offers to callers: routes, topics, commands |
| `fails` | list of strings, or of `{ "when", "then" }` | What fails, and how it recovers |
| `envs` | list of environment ids | The environments that have it. Absent: all of them |
| `perEnv` | `{ "<envId>": { "Label": "value" } }` | What differs per environment |
| `status` | `new`, `changed`, `removed`, `planned` | For a revision; `planned` is documented or intended and not built. Absent: as it is |
| `refs` | list of strings | Requirement ids, as small chips |
| `sources` | list of `{ "doc", "where", "says" }` | "Why it exists and where it comes from"; `doc` is a key of `docs` |
| `links` | list of `{ "kind", "name", "note" }` | The same thing in another design of a kit (last section). Also on a boundary and an edge |
| `note` | string | A small note at the end; an assumption says here that it is one |
| `alone` | string | Why no edge names it, when that is on purpose |
| `outside` | string | Why it sits in no boundary, when boundaries are used and that is on purpose |

Kinds:

| Kind | Legend | For |
| --- | --- | --- |
| `person` | Person | A kind of user or operator |
| `client` | Client | A browser app, a mobile app, a device, a command line |
| `compute` | Service | A long-running service: containers, virtual machines, an application server |
| `function` | Function | Code started by an event: a serverless function, a job, a scheduled task |
| `gateway` | Gateway | A load balancer, an API gateway, a proxy, a firewall |
| `cdn` | Edge | A content delivery network, an edge cache |
| `queue` | Queue or stream | A queue, a topic, a stream, an event bus |
| `database` | Database | Relational, document, key-value, graph, vector |
| `storage` | File or object store | Buckets, file shares, volumes |
| `cache` | Cache | A cache or a search index that can be rebuilt from elsewhere |
| `identity` | Identity | An identity provider, a directory, a role service |
| `secret` | Secret store | Keys, passwords and certificates |
| `model` | Model | A machine-learning model or a model provider |
| `monitor` | Monitoring | Logs, metrics, traces, alarms |
| `pipeline` | Pipeline | Build, test and deploy automation; infrastructure as code |
| `registry` | Registry | Images, packages, artefacts |
| `notify` | Notification | Email, text messages, push, chat |
| `external` | External system | Another organisation's system that fits none of the above |
| `other` | Part | Anything else |

## Edges

| Key | Shape | Meaning |
| --- | --- | --- |
| `from`, `to` | node ids | From the part that starts the connection to the part that receives it |
| `protocol` | string | How: "HTTPS", "SQL over TLS, 5432", "gRPC", "Queue trigger" |
| `label` | string | What for, in a few words |
| `kind` | absent, `async`, `deploy` | Absent: a call, the caller waits (solid). `async`: a message or event, not waited for (dashed). `deploy`: build, deploy or operate, not part of a request (dotted) |
| `both` | `true` | Arrowheads at both ends: a stream, or a call drawn with its answer |
| `auth` | string | How the caller is identified: "Session token", "The service's own role", or "none: public" |
| `data` | string | What crosses: the data, and whether any is personal |
| `envs` | list of environment ids | The environments that have it. Absent: all |
| `status` | `planned` | Not built yet |
| `secondary` | `true` or `false` | Of secondary importance: the detailed views draw it only when the reader presses "All connections", or when a lit flow runs along it. Default: `true` for an edge with `layout: false`, else `false` |
| `layout` | `false` | The line is drawn but does not pull its ends into order: for a line that every part has (logs to monitoring), or one that runs against the main direction |
| `note` | string | Why, and what the reader should know |
| `id` | string | Optional, unique; needed to give the edge a hint in a view |
| `sources` | list | As for nodes |

## Views

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Required, unique |
| `label` | string | The switcher button |
| `title`, `sub` | strings | The canvas heading and its one line |
| `desc` | string | The first lines of the panel's overview |
| `about` | list | As at the top level, for this view only |
| `nodes` | list of node ids | The parts it draws, in the order that breaks ties. Absent: every part. Their boundaries are drawn round them |
| `folded` | list of boundary ids | Boundaries drawn folded to one box when the view opens. A context view is the system view with the system's own boundary folded |
| `flow` | flow id | The flow lit when the view opens: a picture of one feature |
| `direction` | `"LR"` or `"TB"` | For this view, in place of `diagram.direction` |
| `perRow` | number | For boxes no line joins: how many in a row |
| `hints` | `{ "<id>": hint }` | Fix what the layout got wrong (below) |

A hint is keyed by a node id, a boundary id or an edge id:

| Key | On | Meaning |
| --- | --- | --- |
| `rank` | node, boundary | Its column (or row) among its siblings, from 0 |
| `order` | node, boundary | Its place in that column (or row) |
| `direction` | boundary | `"LR"` or `"TB"` for what is inside it |
| `perRow` | boundary | For boxes inside it that no line joins |
| `w` | node | The box's width |
| `fromSide`, `toSide` | edge | The side the line leaves and arrives by: `l`, `r`, `t`, `b` |

The page lays every view out by itself: boundaries nest, calls run in the view's direction, and a
line takes the right-angled path that crosses the fewest boxes. Read the result, and add a hint
only where a stranger would stumble.

## Flows

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the name shown in the overview |
| `view` | view id | The view it is shown in. Absent: the current view if it holds every step, else the first that does |
| `example` | string | The request that starts it |
| `desc` | string | A paragraph above the steps |
| `steps` | list of steps | In order |
| `refs` | list of strings | Requirement ids |
| `note` | string | A closing note: what the user waits for, what it shows |

A step is `{ "from", "to", "says" }`: one hop along an edge, in either direction (an answer runs
back along the call's line). A step may carry `word`: one or two words the Picture writes on that
arrow ("Retrieve", "/api/*"). Or `{ "at", "says" }`: something one part does by itself. Selecting
a flow lights its parts and lines and numbers each hop on its line; selecting a step shows that
hop alone.

## The Picture

The first button in the switcher, and the view the page opens on: the whole design as one poster
a person can read from across a room and keep as an image. It is drawn from the same `nodes`,
`boundaries` and `flows` as every other view, but set out as nested boxes, not as a graph:
boundaries are containers placed in rows, columns and grids, parts are equal cards with a large
icon, a bold name and up to three short lines, and only the chosen flows are drawn, as a few
thick coloured arrows with numbered steps. Everything else is said by what sits in what and
beside what. At the right are a key (one arrow per flow) and "How to read it" (each drawn step
in a sentence); under the picture are strips.

With no `picture` section the page derives one: people and clients as a column at the left, the
boundaries of the largest view as containers, their parts in rows and grids, the first three
flows with up to eight steps each, a "Build and release" strip from the parts that only build
and deploy, and a "Network and security" strip from the trust boundaries, gateways, identity
and secret stores. The section tunes it and adds nothing to the
design: every id in it is a node, a boundary or a flow.

| Key | Shape | Meaning |
| --- | --- | --- |
| `title`, `sub` | strings | The poster's title and its one or two lines. Default: `meta.title`, `meta.lede` |
| `layout` | box | The arrangement (below). Absent: derived |
| `flows` | list of `{ "id", "color", "label", "steps" }` | The flows drawn as arrows, in key order. `color` is `blue`, `orange`, `purple`, `red`, `green`, `pink` or `grey`; `label` is the key's name (default: the flow's title); `steps` lists the step numbers to draw, counted from 1 (default: every step with both ends in the picture). The picture numbers the drawn steps 1, 2, 3 in its own order. Absent: the first three flows |
| `routes` | `{ "<flow id>:<from>><to>": { "fromSide", "toSide" } }` | Where one arrow leaves and arrives (`l`, `r`, `t`, `b`), when the default crosses something |
| `strips` | list of strips | The cards under the picture (below) |

A **box** is a container or a bare group, and its `children` are boxes and parts:

| Key | Shape | Meaning |
| --- | --- | --- |
| `boundary` | boundary id | Draws that boundary as a container: its icon, its label and its note as the caption, its colour. Without `boundary` or `title` the box is a bare group: it only arranges |
| `title`, `caption` | strings | In place of the boundary's label and note; or a titled container that is no boundary |
| `dir` | `"row"` (default) or `"col"` | Children side by side, or one under another |
| `cols` | number | Children in a grid with that many columns, in place of `dir` |
| `gap` | number | The space between children. Default 30; arrows run in it, so leave 40 or more where one turns |
| `valign` | `"top"` | In a row: bare groups start at the top, not the middle |
| `color`, `dashed` | colour name, `true` | In place of the boundary's own colour and outline |
| `children` | list | Each a box; a node id; or `{ "node": id, "lines": [...], "w" }` to say the card's grey lines (up to three; default: the node's `tech`, split at ` · `) or fix its width |

The cards of one container are made the same size; a card grows to fill its cell, but is never
stretched to more than half as wide again. A part is drawn once. A part of kind `person`
is drawn as a figure with its name under it, not as a card.

A **strip** has a `title`, an optional `caption` and `color`, and one of:

| Key | Shape | Drawn as |
| --- | --- | --- |
| `chain` | list of node ids, or `{ "id", "lines" }` | Cards joined left to right by arrows: a release, a pipeline. `notes` (a list of strings) adds sentences under it |
| `cards` | the same | A row of cards with no arrows: supporting services |
| `list` | list of node ids, `"b:<boundary id>"`, or `{ "id", "text" }` | Rows of an icon, a name and one or two lines: network and security. `text` replaces the part's `oneLine` |

Selecting a card, a container's name or a list row opens the same detail as in every other view.
Selecting a flow in the key or in "How to read it" lights its arrows and fades the rest. "Save SVG"
and "Save PNG" keep the diagram on screen as a file made in the page, with nothing sent anywhere:
the picture a repository keeps beside its documents can be saved again from the design whenever
the design changes.

## What the page draws by itself

- **The numbers** at the top: parts, data stores, kinds of people, external systems, connections,
  boundaries, trust boundaries and how many connections cross one, flows, environments, and what
  is planned and not built.
- **A folded boundary** as one box that stands for everything inside it; the lines to its parts
  become one line per neighbour, which lists the connections it stands for.
- **The "at a glance" table**: every part with its kind, technology, where it runs and its owner.
- **The icon list**, in the overview: every icon used and where it came from.
- **The main connections first**, in the detailed views: connections of secondary importance are
  not drawn until the reader presses "All connections", which says how many more there are. The
  boxes of one container share a width, and a line runs in the gutters between boxes, taking a
  detour round a box rather than passing under it.
- **Room for the reader**: every boundary folds (its arrow, or a double-click) and all of them at
  once; the lines say the protocol, how the caller is identified, what for, or nothing; one
  environment can be picked and what it lacks fades; the legend, the detail panel, each section
  of the panel and each card open and close; "Full screen" gives the whole window to the diagram
  and the panel; the search box lights the parts whose name, technology, owner or boundary holds
  the text, and the lines whose protocol does (`/` goes to it); Auto, Light and Dark choose the
  theme. None of this is in the JSON except where the page starts (`start`, `diagram.labels`,
  each view's `folded` and `flow`): it is the reader's, and a reload resets it.

## In a design kit

A technical design kit (the `technical-design-kit` skill) shows several design files on one screen
and links what they share by name. This page works the same opened alone.

- **Kind:** `meta.kind` is `"architecture"`.
- **Names it owns:** every part, by `nodes.<id>.code` when it has one, else by `nodes.<id>.name`:
  services, functions, queues, stores, pipelines, external systems. `code` is the exact name the
  code uses, and it is what a request flow, a flowchart or a pipeline design links to; give one to
  every service and every store. Every boundary, by `boundaries.<id>.label`. The checker warns
  when two parts share a name.
- **In the Picture:** the same select ids work; a part the Picture does not draw opens the first
  detailed view that draws it.
- **What can be selected:** a part, by its id (the key in `nodes`); a boundary, by
  `b:<boundary id>`; a connection, by `e:<id>`, where the id is the edge's `id` or `c<n>` for the
  n-th edge, counted from 1. A part or a connection the current view does not draw opens the
  first view that does.
- **Links out:** `links` on a node, a boundary or an edge names the same thing in another design:
  `{ "kind": "<that design's kind>", "name": "<the name as that design writes it>", "note" }`: a
  database part to the database design's store, a service to the agent design it runs. The panel
  lists them under "In other designs"; inside a kit each is a button that opens that design at
  that thing. The kit's builder reports a link that lands on nothing.
- **Numbers:** parts are `nodes` whose `kind` is neither `person` nor `external`; data stores are
  the parts whose `kind` is `database`, `storage` or `cache`; connections are `edges`; boundaries
  are `boundaries`, trust boundaries those with `trust`; flows are `flows`.
- **The address:** `#select=<select id>` opens the page with that thing selected.
- **Messages:** the page tells the hub when it is ready (`ready`, with the kind and title) and
  what the reader selected (`selected`, with the select id and the part's `code`, or its `name`
  when it has none, or a boundary's `label`), asks it to open a link (`open`), and takes the theme
  and a selection from it. Outside a frame it sends nothing.

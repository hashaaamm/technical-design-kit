# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the chart, the switchers, the detail
panel and the "at a glance" table; nothing else in the file needs changing. `check_design.py`
checks everything below.

Text in any string is escaped when drawn; `` `backticks` `` become code (in the panel and the
tables; a box shows the words without them). Never write `</` in the JSON: write `<\/` instead
(JSON allows it), or the browser ends the block early.

The words are the same for every kind of process. A **process** is one chart: what happens from
one start to each of its ends. A **node** is a box of it: the start, a step, a decision, a wait, a
sub-process or an end. An **edge** is one way from a node to the next. An **actor** is who or what
does a step or takes a decision: a person, a service, a job, a model, an outside system.

Where a node, an actor or a status names something the code or another design owns (a service, a
table, a status value, a function), write the name exactly as it is written there, in backticks,
so the two can be matched later.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `diagram` | `{ "direction", "lanes" }` | Defaults for every process: `direction` `"TB"` (default) or `"LR"`; `lanes` `true` to start with swimlanes on. Optional |
| `actors` | list of actors | Who does the steps: a colour each, a lane each, and the "Who does what" list. At most six read well |
| `processes` | list of processes | One chart each, and a button in the switcher. Required, at least one |
| `start` | process id | The process shown first. Default: the first |
| `flows` | list of named paths | Paths worth telling, listed in their process's overview; selecting one lights it |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"flowchart"` | Required, and always this value: it says which kind of design the file is, for a design kit (last section) |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, As built, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |

## Actors

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Required, unique |
| `label` | string | Required: the name shown on the chart |
| `name` | string | The exact name the code and the other designs use for it, when it is not a person: a service's or a class's name as written there. What a design kit matches on |
| `links` | list of links | What it is in other designs (below) |
| `kind` | `person`, `service`, `job`, `model`, `external` | What it is. `external` is a system outside the one being designed |
| `desc` | string | One line: its part in the processes |

## Processes

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Required, unique |
| `label` | string | The switcher button: a word or two |
| `name` | string | The exact name the code gives the process, when it has one (a function, a job, a workflow) |
| `links` | list of links | What it is in other designs (below) |
| `title`, `sub` | strings | The canvas heading and its one line |
| `trigger` | string | What starts it, in a sentence |
| `subject` | string | What the process carries from start to end, and where its status is kept: "The order, and its `status`" |
| `desc` | string | A paragraph in the overview |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | Extra blocks in the overview |
| `direction`, `lanes` | as in `diagram` | For this process only |
| `nodes` | list of nodes | Below. Exactly one of kind `start` |
| `edges` | list of edges | Below |
| `refs` | list of strings | Requirement ids, as small chips |
| `sources` | list of `{ "doc", "where", "says" }` | Where the process comes from; `doc` is a key of `docs` |
| `note` | string | A small note at the end of the overview |

### Nodes

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Required, unique in its process; not starting with `edge:` |
| `kind` | `start`, `step` (default), `decision`, `wait`, `sub`, `end` | The shape (below) |
| `title` | string | Required: what the box says. A step is a verb and its object; a decision is the question, short; an end is the outcome |
| `actor` | actor id | Who or what does the step, takes the decision, is waited for, or starts the process. Its colour and its lane |
| `sub` | string | One short line under the title (not on a start, a decision or an end) |
| `oneLine` | string | What it does, in one line. Also the "at a glance" table |
| `desc` | string | The paragraph under it |
| `reads`, `changes` | lists of strings | What it reads and what it changes: tables, fields, files, messages sent |
| `status` | string | The status the subject is in after this node, as the code writes it. Drawn as a small label on the box, carried along a path, and listed in the overview |
| `name` | string | The exact name the code gives it, when it has one (a function, a handler). The title stays in plain words |
| `links` | list of links | What it is in other designs (below) |
| `refs` | list of strings | Requirement ids |
| `sources` | list of `{ "doc", "where", "says" }` | Why it is there; for a design read back from code, the file and symbol |
| `note` | string | A small note at the end; an assumption says here that it is one |
| `rank`, `order` | numbers | Layout hints: the row (or column) at least, and its place among nodes that would otherwise tie. Of two nodes after a decision, the one with the lower `order` stays in line with it |
| `col` | number | Layout hint, lanes off: how far aside it sits at least, in columns of 300 (0 is the line of the start). For a node many ways lead to, such as the step every failure goes to |
| `wd` | number | Fixes the box's width |

By kind:

| Kind | Drawn as | Its own keys |
| --- | --- | --- |
| `start` | A pill with a filled dot | `trigger`: what sets the process off, when the process's own `trigger` does not say |
| `step` | A box | |
| `decision` | A diamond | `question`: what it asks, in full. `decidedBy`: `rule` (a rule in code), `model` or `person`. `rule`: the rule in a few words, or where it is written. One edge per answer, each with a `label` |
| `wait` | A dotted box with a clock | `waitFor`: `person`, `timer` or `external`. `waitsFor`: what must come. `timeout`: what happens when nothing comes, with an edge of kind `timeout` when it leads somewhere |
| `sub` | A box with a bar down each side | `process`: the process it stands for, opened by a double-click or the panel's button |
| `end` | A pill with a ring | `outcome`: `ok`, `fail` or `other` (the colour). `means`: what ending here means, for whoever started the process and for the subject |

### Edges

| Key | Shape | Meaning |
| --- | --- | --- |
| `from`, `to` | node ids | Both in this process |
| `label` | string | Required out of a decision: the answer. Elsewhere, when the way is taken ("answered", "3 tries"); short |
| `kind` | absent, `error` or `timeout` | `error`: the step failed (red, dashed). `timeout`: what was waited for did not come (dotted) |
| `says` | string | A sentence on the way: what is carried, what the caller sees |
| `stops` | string | On a way that goes back: what stops the loop |
| `id` | string | Optional, unique in its process |
| `sources` | list | As for nodes |
| `fromSide`, `toSide`, `via`, `labelAt` | | Fix one line by hand: the side it leaves by and arrives at (`t`, `b`, `l`, `r`), the exact corners as `[x, y]`, and where its label sits |

A node other than a decision may have several ways out when all but one are `error` or `timeout`,
or each carries a label.

### Links to other designs

An actor, a process or a node may say what it is, reads or changes in another design of the same
system, as `links`: a list of `{ "kind", "name", "note" }`.

| Key | Shape | Meaning |
| --- | --- | --- |
| `kind` | `database`, `langgraph`, `architecture`, `request-flow`, `release-pipeline`, `flowchart` | The kind of the other design |
| `name` | string | The name exactly as that design writes it: a table's name, a service's, a node's |
| `note` | string | Optional: what this element has to do with it ("the row it inserts") |

The panel lists them under "In other designs". Use one where a step reads or changes a table a
database design owns, runs a graph an agent design owns, or is a call a request-flow design draws.

## Named paths (`flows`)

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the name shown in the overview |
| `process` | process id | The process it runs through |
| `example` | string | The case that takes it |
| `steps` | list of `{ "node", "says" }` | In order, from the start to an end; consecutive nodes are joined by an edge. A node may repeat: this is how a turn round a loop is told |
| `note` | string | A closing note |

## What the page draws by itself

- **The numbers** at the top, for the whole file: processes; steps (every box that is not a start,
  a decision or an end, so waits and sub-processes count); decisions; ends; paths; waits; loops;
  error exits; time limits; doers. The switcher shows each process's count of paths.
- **Every path**: each way from the start to an end that passes no node twice, counted and listed
  with the answers it takes and the status it ends in. A loop adds no path; a sub-process counts
  as one box. Selecting a path lights it and lists its nodes; selecting a step or an end lists the
  paths through it. The count stops at 3000.
- **The walk** ("Walk it"): the reader starts at the start, picks an answer at each decision (a
  click on the panel or the chart, or the keys 1 to 9; Backspace steps back) and follows one path
  to its end, round a loop as often as they like; the way so far is lit and listed, with the
  status it has reached.
- **Lanes**: with "By who does it", each actor's nodes sit in that actor's lane; an end sits with
  what led to it. A lane folds to a strip; its nodes become dots.
- **Loops**: the ways that lead back to a node the process has passed, each with what stops it.
- **Statuses**: every status and the nodes after which it holds.
- **The "at a glance" table**: every node with its kind, who does it, what it does, asks or means,
  what it changes, the status after it and its ways out.
- **The layout**: the longest way on from each node runs straight, and the others step aside. An
  end that leaves a node whose process goes on sits beside that node (one per node; a second one
  goes a row further). `order` changes which way stays in line, `col` moves a node aside, and
  `diagram.direction` turns the chart. Answers that leave a decision by the same corner carry
  their labels where they arrive.
- **Room for the reader**: the legend, the detail panel, each section of the panel and each card
  open and close; "Full screen" gives the whole window to the chart and the panel; a long chart
  starts at a size that can be read, and "Fit" shows all of it; the search box lights the nodes
  whose title, question, status, doer, reads or changes hold the text, and says how many more are
  in other processes (`/` goes to it); Auto, Light and Dark set the colours (Auto follows the
  reader's system). None of this is in the JSON: it is the reader's, and a reload resets it. Only
  `diagram.lanes` and `start` set where the page starts.

## In a design kit

A design file can be framed by the hub page of the `technical-design-kit` skill, beside the other
designs of the same system. Opened alone it behaves exactly as described above.

**Kind.** `meta.kind` is `"flowchart"`.

**Names this design owns.** Its processes, and their steps, decisions, waits, sub-processes and
ends.

| Thing | Its name | Its select id |
| --- | --- | --- |
| A process | `processes[i].name`, else `processes[i].title`, else `processes[i].label` | `processes[i].id` |
| A node (start, step, decision, wait, sub-process, end) | `processes[i].nodes[j].name`, else `processes[i].nodes[j].title` | `processes[i].id` + `::` + `processes[i].nodes[j].id` |

**Names it uses and does not own.** Who does a step: `actors[k].name` (the exact name; `label`
is the display title), found from a node by `processes[i].nodes[j].actor` = `actors[k].id`.
Statuses: `processes[i].nodes[j].status`. Anything in `links`: `actors[k].links`,
`processes[i].links` and `processes[i].nodes[j].links`, each `{ "kind", "name", "note" }`.

**What can be selected.** A process, a node, and a way between two nodes. Select ids are unique
in the file and stable as long as the ids in the JSON are: a process id and a node id may not
contain `::`, and a node id may not start with `edge:`.

| Element | Select id | Example |
| --- | --- | --- |
| A process | `<process id>` | `refund` |
| A node | `<process id>::<node id>` | `refund::in-time` |
| A way | `<process id>::edge:<edge id>`, where the edge id is `edges[n].id`, else `e` and its place in `edges` counted from 1 | `refund::edge:e4` |

**What the page does.** It selects what `#select=<select id>` in its address names, on load and
when the hash changes, switching process when needed; an unknown id does nothing. Framed, it
hides its own theme switch, tells the hub `{ type: "ready", kind, title }` after its first
drawing, then `{ type: "selected", id, name }` for what is selected at that moment and whenever
the reader's selection changes (a node; a
way, with `name` null; or, with nothing selected, the process in view), and `{ type: "open",
kind, name }` when the reader presses a button under "In other designs". It obeys `{ type:
"theme", theme }` (`auto`, `light` or `dark`, not remembered) and `{ type: "select", id }` from
the hub. Its messages carry `source: "design-kit-page"`; it listens only to `source:
"design-kit-hub"`.

**What can be counted, straight from the JSON.**

| Number | Where |
| --- | --- |
| Processes | the length of `processes` |
| Steps | `processes[i].nodes[j]` whose `kind` is `step`, `wait` or `sub`, or absent |
| Decisions, ends, waits | the same list, by `kind`: `decision`, `end`, `wait` |
| Error exits, time limits | `processes[i].edges[n]` whose `kind` is `error`, `timeout` |
| Doers | the distinct `actor` values of the nodes |
| Named paths | the length of `flows` |

Paths and loops are not in the JSON: the page and `check_design.py` work them out the same way
(every way from the start to an end that passes no node twice; every way that leads back to a
node already passed), and the checker prints both per process.

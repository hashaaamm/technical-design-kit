# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the scenario switcher, the lifelines
and messages, the stepper, the detail panel and the "at a glance" tables; nothing else in the file
needs changing. `check_design.py` checks everything below.

Text in any string is escaped when drawn; `` `backticks` `` become code in the panel and are
dropped in the diagram. Never write `</` in the JSON: write `<\/` instead (JSON allows it), or the
browser ends the block early.

The words are the same for every stack. A **participant** is anything that sends or receives: a
person, a client, a service or a part of one, a store, a queue, an outside system. A **scenario**
is one request followed from its start to its end. A **message** is one thing sent from one
participant to another (or to itself). A **frame** is a box around some steps: one of several
branches, an optional part, a loop, parts that run at the same time, or one transaction.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `diagram` | object | Where the page starts (below). Optional |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | Extra blocks in every scenario's overview: what holds for all of them |
| `groups` | list of `{ "id", "label", "desc" }` | Participants that belong together, such as everything inside one deployed service. A group folds into one lifeline |
| `participants` | `{ "<participantId>": participant }` | Every lifeline, left to right in the order written, and its detail panel |
| `scenarios` | list of scenarios | One diagram each, and a button in the switcher |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"request-flow"` | Required, always this value (a file with the older `"sequence"` still opens, with a warning): what a design kit's hub reads to know which page this is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, As built, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |

## `diagram`

| Key | Shape | Meaning |
| --- | --- | --- |
| `start` | scenario id | The scenario drawn first. Default: the first one |
| `detail` | `"full"` (default), `"labels"` or `"calls"` | What each message shows at first: its name with what is sent under it, its name only, or names only with the returns left out |
| `fold` | list of group ids | The groups drawn as one lifeline at first |

## Participants

| Key | Shape | Meaning |
| --- | --- | --- |
| `name` | string | Required, unique: the name the code uses (the class, module, route file, table, queue, bucket), so another design or a search finds the same thing |
| `kind` | `person`, `client`, `service` (default), `store`, `queue`, `external` | Its colour. `client` is software in a person's hands; `external` is a system the project does not own |
| `group` | group id | The group it folds into. Write a group's participants next to each other |
| `oneLine` | string | What it is, in one line |
| `desc` | string | The paragraph under it |
| `facts` | `{ "Label": "value" }` | What a reader should know: where it runs, who owns it |
| `refs` | list of strings | Requirement ids, as small chips |
| `sources` | list of `{ "doc", "where", "says" }` | "Where it comes from"; `doc` is a key of `docs`, `where` the file and symbol or the section |
| `links` | list of `{ "kind", "name", "note" }` | What it is in another design: `kind` is that design's kind (`database`, `langgraph`, `architecture`, `flowchart`, `release-pipeline`, `request-flow`), `name` the name exactly as that design writes it, `note` optional. Drawn under "In other designs" |
| `note` | string | A small note at the end; an assumption says here that it is one |

## Scenarios

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Required. Unique id (no colon); the name in the switcher |
| `kind` | `main` (default), `alternative`, `failure` | The dot's colour. A design needs at least one path that is not the happy one |
| `example` | string | The concrete request that starts it, under the canvas heading |
| `desc` | string | A paragraph in the overview |
| `trigger`, `outcome` | strings | What starts it, and how it ends: what is saved, and what the user is left with |
| `basedOn` | scenario id | The scenario this one is a variation of. The page finds how many first messages are the same and draws a line where they part |
| `participants` | list of participant ids | Its lifelines, in order. Default: every participant its steps touch, in the order of `participants` |
| `steps` | list of steps | Required: in time order (below) |
| `refs`, `sources`, `links`, `note` | | As for participants |

## Steps

`steps` is one flat list, read top to bottom. Each step is one of five things, told apart by its
keys.

### A message: `from` and `to`

| Key | Shape | Meaning |
| --- | --- | --- |
| `from`, `to` | participant ids | Required. The same id twice is a call to itself |
| `label` | string | Required: the call as the code names it (`POST /orders`, `save(order)`, `order.created`) |
| `kind` | `sync` (default), `async`, `return`, `stream` | `sync`: the sender waits for the answer. `async`: sent, not waited for (an event, a user's click, a job put on a queue). `return`: the answer to a `sync` call. `stream`: many messages over one open connection, drawn once |
| `id` | string | Unique in its scenario; not a number, no `::`. Needed for a `return` to name it with `of`, and it makes the message's select id stable (below) |
| `of` | message id | On a `return`: the call it answers. Without it, the latest unanswered call between the same two, the other way round |
| `sends` | string, or list of strings | What is sent: the body, the arguments, the event's fields. On a `return`: what comes back |
| `returns` | string, or list of strings | On a `sync` call: what comes back, when the answer needs no arrow of its own. The page then draws no return for it |
| `protocol` | string | What carries it: HTTPS, SQL, gRPC, a function call |
| `timeout` | string | How long the sender waits before giving up, starting with a number and a unit (`10 s`, `250 ms`) so the checker can compare it with the call around it |
| `retry` | string | Whether, when and how often it is sent again |
| `idempotency` | string | What makes a second copy safe: a key, a unique constraint, an operation that changes nothing the second time |
| `sees` | string | What the user sees from this point on. The page keeps showing the latest one while stepping |
| `error` | `true` | It reports a failure: drawn in red |
| `lost` | `true` | It never arrives: drawn stopping short, with a cross. A lost `sync` call waits for nothing |
| `open` | string | On a `sync` call with no answer drawn: why (the scenario ends before it) |
| `desc`, `note` | strings | A paragraph, and what the reader should know |
| `refs`, `sources`, `links` | | As for participants. A call that reads or writes a table links to it: `{ "kind": "database", "name": "orders" }` |

Messages are numbered in the order written; the numbers stay the same when the reader folds a
group or filters, so "message 7" always means the same message. A lifeline carries a bar from a
`sync` call to its `return`: that participant is busy with the call.

### A frame opens: `frame`

| Key | Shape | Meaning |
| --- | --- | --- |
| `frame` | `alt`, `opt`, `loop`, `par`, `break`, `critical`, `tx` | `alt`: one of several branches. `opt`: only if. `loop`: repeated. `par`: at the same time. `break`: leaves what is around it. `critical`: nothing else may come between. `tx`: one transaction or unit of work |
| `label` | string | The condition of the frame, or of its first branch: "the key is known", "until accepted, three times at most". For `tx`: what it holds together |
| `on` | participant id | `tx` only: the participant that holds the transaction |

### A further branch: `else` or `and`

`{ "else": "the condition" }` starts the next branch of an `alt`; `{ "and": "what runs beside it" }`
the next of a `par`. Neither is valid anywhere else.

### A frame closes: `end`

| Key | Shape | Meaning |
| --- | --- | --- |
| `end` | frame kind, or `true` | Closes the innermost open frame. Naming the kind lets the checker catch a frame closed out of order |
| `result` | `commit` (default) or `rollback` | `tx` only: how it ends, drawn at the bottom of the band |
| `label` | string | `tx` only: what the commit makes true ("both rows or neither"), or why it rolls back |

A frame opens and closes inside the same branch of the frame around it. A transaction that ends
differently in two branches is two `tx` frames, one in each.

### A note: `note`

| Key | Shape | Meaning |
| --- | --- | --- |
| `note` | string | The text |
| `over` | participant id, or list | The lifelines it sits over. Default: all of them |

## What the page draws by itself

- **The numbers** at the top: participants, groups, scenarios, failure paths, messages, messages
  not waited for, transactions, calls with a timeout, calls sent again on failure.
- **The heads** of the lifelines, which stay at the top of the canvas while the messages scroll
  under them, and a bracket over each group.
- **Stepping**: Next, Previous, Play and a slider move through a scenario one message at a time
  (the arrow keys and the space bar too); the path so far stays lit, what is still to come fades,
  and "On screen" shows what the user sees at that point.
- **Following one call**: selecting a message lights it, its answer and everything that happens
  between the two.
- **One participant's messages**: selecting a head lights them; "Draw only its messages" removes
  the rest, and the lifelines nobody then speaks to.
- **Folding**: a group becomes one lifeline, the messages between its members are hidden and
  counted, and the numbers of the others do not change.
- **The address**: `#<scenario id>:<message number>` opens the page at that message, so a link
  can point at one step.
- **The "at a glance" tables**: every scenario with its counts, and every distinct call with its
  protocol, timeout, retry and what makes a second copy safe.
- **Room for the reader**: the legend, the detail panel, each section of the panel and each card
  open and close; "Full screen" gives the whole window to the diagram and the panel; the search
  box lights the messages whose name, payload or participant holds the text (`/` goes to it);
  Auto, Light and Dark set the colours (Auto follows the reader's system). None of this is in the
  JSON: it is the reader's, and a reload resets it. Only `diagram` sets where the page starts.

## In a design kit

A design file can stand alone, or be framed by the hub page of the `technical-design-kit` skill,
which shows several designs under one navigation bar, links what they share by name and
cross-checks them. Opened alone, the page behaves exactly as described above.

**Kind.** `meta.kind` is `"request-flow"`. The kit and the checker still read the older `"sequence"`.

**Names this design owns.** Nothing a request-flow design names is its own alone: it draws things
other designs define, so its names must match theirs.

| Thing | The name, as the code writes it | Its select id |
| --- | --- | --- |
| A participant (a person, client, service, store, queue or outside system) | `participants.<participantId>.name` | `participant:<participantId>` |
| A scenario (one request, start to end) | `scenarios[i].title` (its id is `scenarios[i].id`) | `scenario:<scenarios[i].id>` |
| A message (one call, event or return) | `scenarios[i].steps[j].label`, for the steps that have `from` and `to` | `<scenarios[i].id>::<steps[j].id>`, or `<scenarios[i].id>::<number>` when the step has no `id` |
| A group of participants | `groups[i].label` | `group:<groups[i].id>` |

A message's number is its place among the messages of its scenario, counted from 1 in the order
written (frames, branches, ends and notes are not counted). A number moves when a message is
added before it; an `id` does not, so give an `id` to any message another design points at.

**What another design calls the same thing.** `links` on a participant, a scenario or a message:
`participants.<participantId>.links[]`, `scenarios[i].links[]`, `scenarios[i].steps[j].links[]`,
each `{ "kind", "name", "note" }`.

**Selectable.** Participants, scenarios, messages and groups, by the ids above; they are unique
in the file. Selecting a participant that takes no part in the scenario drawn switches to the
first scenario it does take part in; selecting a message switches to its scenario, and unfolds a
group or drops a filter that hides it; selecting a group folds it. An unknown id does nothing.

**Countable.**

| Number | Where it is read |
| --- | --- |
| Participants | The keys of `participants` |
| Groups | `groups` |
| Scenarios | `scenarios` |
| Failure paths | The scenarios with `kind: "failure"`, or with a step that has `error` or `lost` |
| Messages | The steps of every scenario that have `from` and `to` |
| Messages not waited for | Of those, the ones with `kind` `async` or `stream` |
| Transactions | The steps with `"frame": "tx"` |
| Calls with a timeout, calls sent again | The messages with `timeout`, and with `retry` |

**What the page and the hub say to each other.** Messages from the page carry
`source: "design-kit-page"`; the page acts only on messages with `source: "design-kit-hub"`.

| Direction | Message | When |
| --- | --- | --- |
| Page to hub | `{ type: "ready", kind, title }` | After the first drawing |
| Page to hub | `{ type: "selected", id, name }` | Whenever the reader's selection changes; with nothing selected, the scenario drawn |
| Page to hub | `{ type: "open", kind, name }` | The reader pressed a name under "In other designs" |
| Hub to page | `{ type: "theme", theme }` | `auto`, `light` or `dark`; the page does not remember a theme the hub sets, and hides its own switch |
| Hub to page | `{ type: "select", id }` | Select that element |

The address does the same as `select`: `#select=<select id>`, percent-encoded. Opened alone, the
names under "In other designs" are plain chips.

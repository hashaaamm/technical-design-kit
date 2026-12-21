# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the diagrams, the switchers, the
detail panel and the "at a glance" tables; nothing else in the file needs changing.
`check_design.py` checks everything below.

Text in any string is escaped when drawn; `` `backticks` `` become code. Never write `</` in the
JSON: write `<\/` instead (JSON allows it), or the browser ends the block early. **No secret value
goes anywhere in the file**: an identity or a secret is named, its value never written.

The words are the same for every CI system. A **pipeline** is one file or definition the system
runs (a workflow, a pipeline, a build plan). A **job** is one unit of it that runs on its own
runner. An **event** is what starts a pipeline. A **gate** is anything that must open before
something may happen: checks that must pass, a review, an approval, the rules of a protected
environment. An **artifact** is a thing one job makes and another uses or deploys. An
**environment** is a place a deploy lands. An **identity** is what a job runs as.

**An id names one thing in the whole design**: events, pipelines, jobs, gates, artifacts,
environments, identities, branches and steps by hand share one set of ids, because flows, gates and
tables point at any of them by id. Where another design owns a thing (a service, a table), keep its
`name` exactly as that design or the code writes it.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `platform` | `{ "name", "facts": { "Label": "value" }, "note" }` | What runs the pipelines, and what holds for all of them. `name` is required |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `diagram` | `{ "title", "sub", "detail" }` | The heading of the whole route; `detail` is `names`, `full` (default) or `jobs`: how much each box shows at first; under `jobs` a pipeline's box in the whole route lists its jobs |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | Extra blocks in the overview: what holds everywhere, naming, what is out of scope |
| `stages` | list of `{ "id", "label", "desc" }` | The lanes of a pipeline's own view, left to right: Check, Build, Deploy, ... |
| `route` | `{ "lanes": [ { "id", "label", "desc" } ] }` | The lanes of the whole route, left to right: where a change is on its way. Without lanes there is no route view |
| `branches` | `{ "<id>": { "name", "oneLine", "protection" } }` | Columns of "What guards what" |
| `events` | `{ "<id>": event }` | What starts a pipeline |
| `pipelines` | `{ "<id>": pipeline }` | A view each, and a box in the route |
| `jobs` | `{ "<id>": job }` | Every job box, and a row of its pipeline's box in the route |
| `gates` | `{ "<id>": gate }` | Every gate, drawn in the path in front of what it guards |
| `artifacts` | `{ "<id>": artifact }` | What is handed from job to job |
| `environments` | `{ "<id>": environment }` | Where deploys land, and how each goes back |
| `identities` | `{ "<id>": identity }` | What jobs run as |
| `manual` | list of steps by hand | What a person still does |
| `icons` | `{ "<iconId>": { "name", "svg" or "data", "source" } }` | Optional: products' own marks, embedded, for the Picture. `svg` is the owner's `<svg>` element as published (write `<\/` for `</`), or `data` a `data:image/...` URI; `source` says where it was taken from and when. Drawn as an image on a white tile, never recoloured. An id must not be a built-in icon's name |
| `picture` | object | Optional: tunes the Picture view, the route as a poster (below). Without it the page draws one from the route |
| `flows` | list of flows | One change followed step by step, the path lit |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"release-pipeline"` | Required, and always this value: what a design kit's hub reads to know which page this is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, As built, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |

## What every item may carry

`name` (required: the name shown), `code` (the name exactly as the code writes it, where that is
not the name shown: a job's id in its pipeline file, a pipeline's file name, a role's name), `links`
(what this thing is in another design: a list of `{ "kind", "name", "note" }`, where `kind` is that
design's `meta.kind` (`database`, `langgraph`, `architecture`, `request-flow`, `flowchart`,
`release-pipeline`) and `name` the name as that design writes it; the panel lists them under "In
other designs"), `oneLine`, `desc`, `status` (`new`, `changed` or `removed`, for a revision),
`refs` (requirement ids, as chips), `sources` (a list of `{ "doc", "where", "says" }`; `doc` is a
key of `docs`, `where` a file and its lines or a section) and `note` (an assumption says here that
it is one).

## Events

| Key | Shape | Meaning |
| --- | --- | --- |
| `kind` | `push`, `pull_request`, `tag`, `release`, `schedule`, `manual`, `pipeline`, `commit`, `other` | Required. `manual` is a person starting a run; `pipeline` is another pipeline finishing |
| `by` | string | Who or what causes it |
| `branch` | branch id | The branch it lands on; a gate that guards the event then guards that branch |
| `when` | string | For a schedule |
| `lane` | route lane id | Where it sits in the whole route. Without it, it is drawn only in the pipelines it starts |
| `after` | list of ids, or of `{ "id", "label" }` | What comes before it on the route when no pipeline connects them: a pull request before its merge, an environment a person looks at before releasing. Drawn dashed |

## Pipelines

| Key | Shape | Meaning |
| --- | --- | --- |
| `file` | string | Where it is defined |
| `triggers` | list of `{ "event", "paths", "filter", "detail", "route" }` | Required, at least one. `paths` are the trigger's path patterns as the system writes them, in order; `filter` is `pipeline` (default: no match, no run) or `jobs` (it starts anyway and its jobs are skipped); `detail` is a line of anything else: branches, tags, inputs; `route: false` leaves this trigger's line off the whole route (a check that runs again after the merge and that nothing waits for) |
| `concurrency` | string | What happens when two runs meet |
| `lane` | route lane id | Where its box sits in the whole route. A pipeline with no lane is left off the route and listed beside it |

The page evaluates `paths` for "A changed file: what runs?": `*` within one folder, `**` across
folders, `?` one character, and a leading `!` takes a file back out; the last pattern that matches
decides. Only `push`, `pull_request` and `commit` events are asked. Write patterns the system reads
differently in `detail` instead.

## Jobs

| Key | Shape | Meaning |
| --- | --- | --- |
| `pipeline` | pipeline id | Required |
| `stage` | stage id | Its lane in the pipeline's view |
| `needs` | list of job ids | Jobs of the same pipeline it waits for. Jobs with the same needs run in parallel |
| `when` | string | The condition it runs under, in words |
| `matrix` | string | What it runs once per: "environment", "runtime version" |
| `runsOn` | string | The runner |
| `identity` | identity id | What it runs as. Absent means it holds no credentials |
| `manual` | `true` | Only a person starts it |
| `steps` | list of strings, or of `{ "name", "says" }` | What it does, in order |
| `uses` | list of artifact ids | What it takes in |
| `produces` | list of artifact ids | What it hands on |
| `env` | environment id | The environment it acts on |
| `deploys` | `{ "what", "order", "verify", "onFail" }` | Present when it changes what `env` runs. `what`: artifact ids or words; `order`: the steps in order (a migration before the new code); `verify`: what is checked afterwards; `onFail`: what happens when that fails |
| `onFail` | string | What its own failure stops |
| `minutes` | number | About how long it takes; the pipeline's panel adds up its longest chain |

## Gates

| Key | Shape | Meaning |
| --- | --- | --- |
| `kind` | `check`, `review`, `approval`, `environment`, `policy`, `manual`, `schedule` | Required |
| `who` | string | Who may pass it, or that nobody passes it by hand |
| `requires` | list of job ids | The jobs whose result it waits for |
| `guards` | list of event, job, environment or branch ids | What cannot happen until it opens. Guarding a job puts the gate in front of that job; guarding an event puts it in front of the event |
| `enforcedBy` | string | The setting or the code that makes it hold |
| `onFail` | string | What happens while it stays shut |
| `lane` | route lane id | Only to move it in the whole route |

## Artifacts

| Key | Shape | Meaning |
| --- | --- | --- |
| `kind` | string | image, bundle, package, plan, report, ... |
| `tag` | string | How one is told from the next |
| `store` | string | Where it is kept |
| `retention` | string | For how long |
| `immutable` | boolean | Whether a tag can be moved |
| `from` | string | Where it comes from when no job here makes it |

An artifact made in one pipeline and used in another is drawn between them in the whole route.

A pipeline can feed the gate in front of the very event that starts it again (it plans on the pull
request and applies after the merge). The route then draws that second trigger as the way back: a
line that returns under the lanes.

## Environments

| Key | Shape | Meaning |
| --- | --- | --- |
| `holds` | list of strings | What is deployed there |
| `lane` | route lane id | Where it sits in the whole route |
| `promotedFrom` | environment id | The environment a change comes from |
| `promotion` | string | How it is promoted |
| `protection` | string | The environment's own rules |
| `rollback` | `{ "code", "data", "time", "by", "limits" }` | How the code goes back, how the data does (or that it does not), how long it takes, who does it, and where it stops working |
| `deployedBy` | string | Who deploys it by hand, when no job does |

## Identities

| Key | Shape | Meaning |
| --- | --- | --- |
| `kind` | string | A short-lived role, a deploy key, a service account |
| `trusts` | string | Which runs may take it |
| `lifetime` | string | How long a session lasts |
| `may`, `mayNot` | lists of strings | What it may touch, and what it deliberately may not |

## `manual`

`{ "id", "title", "who", "when", "how", "why", "at", "sources" }`: `at` lists the ids on the route
where the step happens, which the page lights.

## Flows

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the name shown in the overview |
| `example` | string | The change that is followed |
| `view` | pipeline id | Follow it inside one pipeline. Default: the whole route |
| `steps` | list of `{ "at", "says", "result" }` | In order; `at` is any id; `result` is `pass`, `fail`, `wait`, `skip` or `rollback` |
| `note` | string | A closing note |

Stepping through a flow lights each step's box and the lines that lead to it; a failed step and
the lines into it turn red, a rollback's amber. Write at least one flow that fails and one that
rolls back.

## `picture`

The Picture view is the page's first view: the whole route as a poster of six to eight big cards
and a few bold arrows, with summary cards under it, on one 16:9 screen. It draws only what the
design holds: each card **stands for** events, pipelines, gates, artifacts and environments by
their ids, and selecting a card lists them. The section holds what a poster needs and the detailed
views do not. Leave it out and the page still draws a poster from the route: a card for what starts a change,
one for the pipelines that check it, the branch, what a merge runs, each environment, and the step
a person takes to release, with the arrows' pills taken from the triggers and gates. Add it to
choose the cards and their words.

| Key | Shape | Meaning |
| --- | --- | --- |
| `title`, `subtitle` | strings | The picture's heading, and one sentence that states the model |
| `stages` | list of stages | The cards, in order, left to right |
| `arrows` | list of `{ "from", "to", "label", "manual" }` | Between two stages' ids. `label` is the pill on the arrow: what makes the change move. `manual: true` draws the arrow a person must trigger, dashed and in another colour. Without `arrows`, each stage points at the next |
| `branch` | `{ "title", "lines" }` | The branch strategy card, a checklist. Without it: one line per entry of `branches` |
| `environments` | `{ "<environmentId>": [lines] }` | Short lines for an environment's row in the Environments card. Without it: its stage's pill, its `oneLine` and what it runs |
| `summary` | `{ "title", "steps" }` | The workflow summary: the route as five to seven numbered sentences. Without it: the first flow that neither fails nor rolls back |
| `rollback` | `{ "title", "lines" }` | The rollback card; a line is a string or `{ "text", "sub" }`. Without it: each environment's `rollback.code` and `time` |

A stage:

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Required. The id shares the design's one set of ids; it is the stage's select id |
| `stands` | list of ids | What the card is a picture of. A job is covered when it or its pipeline is listed |
| `kind` | `plain`, `checks`, `steps`, `env` | `plain`: an icon, a title and a line (who changes the code, a branch). `checks`: a checklist with ticks. `steps`: a list of steps, an icon each. `env`: an environment, with its pill and what runs there. Default: `env` when it stands for an environment, else by its lines |
| `icon` | an icon's name | `people`, `person`, `pr`, `branch`, `pipeline`, `check`, `tick`, `box`, `tag`, `rocket`, `flask`, `gate`, `doc`, `layers`, `list`, `undo`, `cloud`, `database`, `globe`, `clock`, `shield`, `code`, `key`. Neutral glyphs drawn by the page. Or an id in the design's `icons`: that product's own mark |
| `sub` | string | A line under the title |
| `pill` | string | For an environment: how it is deployed, as a coloured pill |
| `runs` | string | For an environment: what runs there, in words |
| `lines` | list of strings, or of `{ "text", "sub", "icon" }` | Two to four short lines: a checklist, or steps with an icon each |
| `tone` | `blue`, `purple`, `green`, `amber`, `pink`, `red`, `grey` | The card's colour |
| `col` | number | The column it sits in. Two stages with the same `col` are stacked, as an environment above the release step that follows it. Default: one column each |
| `links`, `note` | | As for every item |

Keep lines short: the page measures the text and grows a card to hold it, and a picture that grows
past 16:9 no longer fits one screen. An arrow runs straight between neighbours, or with one turn;
order the stages so that no arrow has to pass a card.

## What the page draws by itself

- **The numbers** at the top: pipelines, jobs, gates, environments, artifacts, identities,
  triggers, steps by hand, jobs that deploy.
- **The picture**: the route as a poster (above), the view the page opens on. "Save" writes what is
  drawn, in any view, as an SVG or a PNG file, made in the page.
- **The whole route**: triggers, pipelines, the gates in front of merges and deploys, artifacts
  handed between pipelines, and environments, lane by lane, on a grid. It shows the spine: a line
  that skips a lane, runs backwards or only acts without deploying is drawn when the reader
  presses "All connections", and a pipeline's box lists its jobs under "With jobs".
- **One view per pipeline**: what starts it, its jobs stage by stage, each gate in the path in front
  of the job it guards, artifacts between the jobs that make and use them, and the environment a job
  reaches.
- **Tables**: what guards what (each gate against every branch and environment), environments with
  promotion and rollback, what a person does by hand, and every job.
- **For the reader**: follow one change step by step (Back, Play, Next, Whole path); type a
  changed file's path to see which pipelines it starts; light the jobs that hold credentials,
  deploy, sit behind a gate or are started by hand; light what waits on a job when it fails; fold a
  lane or all of them; fold a pipeline's rows; the legend, the detail panel, each section of the
  panel and each card open and close; "Full screen"; the search box (`/` goes to it); Auto, Light
  and Dark. None of this is in the JSON: it is the reader's, and a reload resets it. Only
  `diagram.detail` sets where the page starts.

## In a design kit

A design kit's hub page (the `technical-design-kit` skill) can show this file in a frame beside
other designs, link things across them by name and cross-check them. Opened alone, the page is
unchanged. What the hub's builder needs, without guessing:

**Kind.** `meta.kind` is `"release-pipeline"`.

**Select ids.** A select id is the element's own key in the JSON, as it stands: every set below
shares one id space, so a key is unique in the file and needs no prefix, and it is stable for as
long as the key is. In the Picture view, selecting an element lights the stage that stands for it; an element no stage
stands for, or that the current detailed view does not draw, opens the view that draws it.

| Selectable | JSON path to the element | Select id | Its exact name |
| --- | --- | --- | --- |
| Pipeline | `pipelines.<id>` | `<id>` | `pipelines.<id>.code` when present (the file's name), else `.name`; the path is `.file` |
| Job | `jobs.<id>` | `<id>` | `jobs.<id>.code` when present (the job's id in the pipeline file, unique only inside `jobs.<id>.pipeline`), else `.name` |
| Gate | `gates.<id>` | `<id>` | `gates.<id>.name` |
| Artifact | `artifacts.<id>` | `<id>` | `artifacts.<id>.name` |
| Environment | `environments.<id>` | `<id>` | `environments.<id>.name` |
| Trigger | `events.<id>` | `<id>` | `events.<id>.name` |
| Identity | `identities.<id>` | `<id>` | `identities.<id>.code` when present, else `.name` |
| Branch | `branches.<id>` | `<id>` | `branches.<id>.name` |
| Step by hand | `manual[n]` | `manual[n].id` | `manual[n].title` |
| Stage of the picture | `picture.stages[n]` | `picture.stages[n].id`; with no `picture` section, `stage:<route lane id>` | `picture.stages[n].title` |

**Names this design owns.** Pipelines, jobs, gates, artifacts (as the pipeline hands them on),
environments (as places a deploy lands), triggers and steps by hand. It does not own what an
environment runs, what a job deploys or what an identity is in the cloud: those belong to an
architecture or a database design, and an element says so in its `links`.

**Links to other designs.** `links` on any element above: `<path to the element>.links[n]` is
`{ "kind", "name", "note" }`.

**Countable.** Pipelines: the keys of `pipelines`. Jobs: the keys of `jobs`; a job deploys when it
has `deploys`. Gates: the keys of `gates`. Environments: `environments`. Artifacts: `artifacts`.
Identities: `identities`. Triggers: `events`. Steps by hand: the length of `manual`. Flows: the
length of `flows`.

**Messages.** The page listens for `{ "source": "design-kit-hub", "type": "theme", "theme" }` (the
hub owns the theme: the page's own switch is hidden and nothing is saved) and
`{ "source": "design-kit-hub", "type": "select", "id" }`; an unknown id does nothing. It sends, with
`"source": "design-kit-page"`: `{ "type": "ready", "kind", "title" }` after its first drawing;
`{ "type": "selected", "id", "name", "title" }` whenever the reader's selection changes (`name` is
the exact name above, `title` the name shown, all three `null` when nothing is selected); and
`{ "type": "open", "kind", "name" }` when the reader selects an "In other designs" button. A link
that ends `#select=<id>` selects that element when the page opens, framed or alone.

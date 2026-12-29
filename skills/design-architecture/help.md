# Help: design-architecture

**What it does.** Draws a system's architecture as one page: the parts, where they run, what they talk to, the trust
boundaries and the main flows. The page opens on one picture of the whole design, with detailed diagrams behind it.

**Use it when** an architecture has to be shown to people, settled before it is built, or drawn from what is built.

## How to call it

It takes the mode from your words and from `from:` and `revise:`. When they do not say, it asks.

| You type | What happens |
| --- | --- |
| `/design-architecture` | Finds the requirements, rules, infrastructure and services, says what it found, and asks which mode |
| `/design-architecture the parcel service` | The same, for the system or part you name |
| `... from: docs/architecture.md` | Draw: the architecture is given, as notes, a document or a file. Nothing is redesigned |
| `/design-architecture draw what is built` | Reflect: reads the infrastructure, pipeline and service code, and draws that |
| `... revise: docs/designs/architecture.html` | Revise: changes that design file, and marks what is new, changed and removed |
| `... requirements: docs/prd.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... infra: infra/terraform` | Reads the infrastructure code you name |
| `... out: docs/designs/architecture.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| An architecture that is decided, in a document, notes or your head | Draw | Draws it as given, and asks only what the picture needs |
| Requirements, and no architecture yet, or a new part to add | Design | Settles it with you, one question at a time |
| A design file, and a change | Revise | Changes only what the change touches |
| A system that is built, and no drawing | Reflect | Reads the code. Asks only what the code cannot say |

## Which skill instead

| The question is | Use |
| --- | --- |
| What is stored, in which tables | `design-database` |
| The path of one request, message by message | `design-request-flow` |
| The steps and decisions of a process | `design-flowchart` |
| The inside of an agent graph | `design-langgraph` |
| The way from a commit to production in detail | `design-release-pipeline` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say. It opens in any browser, with nothing loaded from the network, and the
picture saves as an SVG or a PNG. What is not decided is listed in it as open questions. When you ask, or when an
architect writes next: `<name>-architecture-brief.md` beside it, as Markdown for an agent to read.

## What it never does

It writes no infrastructure, no configuration and no code. It does not redesign an architecture that was handed over
to be drawn, and it does not guess: what nobody answered is an open question. It never overwrites a file, publishes,
commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. Network access once, to fetch each part's
logo from its owner. `technical-design-kit.yaml` is optional: it sets whether a fresh worker makes the design (the
default), and on which model and effort.

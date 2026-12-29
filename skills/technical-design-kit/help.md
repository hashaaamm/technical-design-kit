# Help: technical-design-kit

**What it does.** Proposes which designs a project needs, runs the design skill for each one you approve, and builds
one hub page over them. The hub shows every design under one navigation bar, links what they share by name, and lists
their open questions and the contradictions between them.

**Use it when** you want the technical design of a whole system or a new part of one, want an existing repository
drawn, or have several design files and want them on one screen and checked against each other.

## How to call it

It takes the mode from your words, not from a flag.

| You type | What happens |
| --- | --- |
| `/technical-design-kit` | Finds the requirements, rules, code and design files, says what it found, and proposes the designs. Nothing runs before your yes |
| `/technical-design-kit the returns service` | Design: the same, for the system or part you name |
| `/technical-design-kit document this repository` | Document: each design is drawn from the code as it is built |
| `/technical-design-kit designs: docs/designs/*.html` | Compose: builds only the hub over design files that exist |
| `/technical-design-kit sync with pull request 128` | Sync: updates the designs a change touches, then the hub and the brief |
| `/technical-design-kit connect to BMAD` | Connect: makes BMAD's agents follow the design-first order. Also `check` and `disconnect` |
| `... requirements: docs/prd.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... out: docs/designs/index.html` | Where the hub file goes. The designs go in the same folder |
| `... bundle` | Also writes one file that carries the designs inside it, as a copy to send |

## Which diagram for which case

Only one design is wanted: call its skill directly. Each has its own `help`.

| The work is about | Skill |
| --- | --- |
| The parts of a system, where they run, what they talk to, the trust boundaries | `design-architecture` |
| What is stored: tables, relations, keys, indexes, queries | `design-database` |
| An agent graph: nodes, state, routing, tools, human checkpoints | `design-langgraph` |
| One request across parts, in time order: who calls whom, what waits, transactions, retries, failure paths | `design-request-flow` |
| A process: what starts it, its steps, decisions and ends | `design-flowchart` |
| How the screens will look, and two or three looks to compare | `design-ui` |
| How a change travels from a commit to production, and back out | `design-release-pipeline` |
| Several of these, a whole system, or whether the designs agree | `technical-design-kit` |

## Which mode to choose

| You have | Mode |
| --- | --- |
| Requirements, and nothing built | Design |
| Code, and no drawing of it | Document |
| Design files, and no hub, or one design changed | Compose |
| Designs, and an epic, a story, a build or a pull request that changed what they settle | Sync |
| A BMAD project whose agents do not use the designs | Connect |

## What you get

One HTML file per design and the hub, in one folder that you agree to before anything runs. Each file opens from disk,
with nothing loaded from the network. When the architecture is written next, or when you ask: `<name>-design-brief.md`
beside the hub, and `<design>-brief.md` beside each design, as Markdown for an agent to read. With `bundle`: one more
file that holds everything, as a copy.

## What it never does

It writes no code. It runs no design you did not approve, and it does not answer a design's questions for you. It does
not settle a contradiction between designs by guessing. It never edits the hub by hand, never changes an agent's
instruction files without your yes to the change shown, and never publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages. The design skills installed beside this one: a kind with no skill installed is not
offered. A browser, to look at the pages. `technical-design-kit.yaml` is optional: it sets whether each design is made
by a fresh worker (the default), and on which model and effort. Connect needs a BMAD project, and `uv` or Python 3.11
or later.

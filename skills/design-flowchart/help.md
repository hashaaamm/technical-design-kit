# Help: design-flowchart

**What it does.** Designs a process with you and writes it as one page with a chart: what starts it, the steps and
who does each, the decisions with every answer, the waits, loops, errors and ends. The reader can walk the chart by
picking an answer at each decision.

**Use it when** a process or workflow has to be agreed before it is built, changed, or shown as the code or a written
procedure runs it today. The process can be run by software, by people or by both.

## How to call it

It takes the mode from your words and from `revise:`. When they do not say, it asks.

| You type | What happens |
| --- | --- |
| `/design-flowchart` | Finds the requirements, rules and existing code, says what it found, and asks which mode |
| `/design-flowchart how a refund is approved` | The same, for the process you name |
| `/design-flowchart draw how the import job runs` | Reflect: reads the code or the procedure, and draws that |
| `... revise: docs/designs/refund.html` | Revise: changes that design file |
| `... requirements: docs/spec.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... code: src/refunds` | Reads the code or procedure you name |
| `... out: docs/designs/refund.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| A process that is not built or not agreed | Design | Settles it with you, one step at a time |
| A design file, and a change | Revise | Changes only what the change touches |
| A process that runs in code or in a written procedure, and no drawing | Reflect | Reads it. Asks only what the code cannot say |

## Which skill instead

| The question is | Use |
| --- | --- |
| Calls between services for one request: who waits, timeouts, retries | `design-request-flow` |
| The routing inside an agent graph | `design-langgraph` |
| The jobs, gates and environments between a commit and production | `design-release-pipeline` |
| Which parts exist and where they run | `design-architecture` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say. It opens in any browser, with nothing loaded from the network. A request
that holds more than one process gives one file with each process in it. What is not decided is listed as open
questions. When you ask, or when an architect writes next: `<name>-flowchart-brief.md` beside it, as Markdown for an
agent to read.

## What it never does

It writes no code and no other document. It does not guess: what nobody answered is an open question. It never
overwrites a file, publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. `technical-design-kit.yaml` is optional:
it sets whether a fresh worker makes the design (the default), and on which model and effort.

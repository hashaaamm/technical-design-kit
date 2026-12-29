# Help: design-request-flow

**What it does.** Designs how one request travels through a system and writes it as one page of sequence diagrams:
who calls whom, in time order, what waits and what does not, transactions, timeouts and retries, what the user sees,
and the failure paths. The reader can step through a scenario one message at a time.

**Use it when** a request that crosses several parts has to be settled before it is built, changed, or drawn from the
code that handles it.

## How to call it

It takes the mode from your words and from `revise:`. When they do not say, it asks.

| You type | What happens |
| --- | --- |
| `/design-request-flow` | Finds the requirements, rules and existing code, says what it found, and asks which mode |
| `/design-request-flow placing an order` | The same, for the request or requests you name |
| `/design-request-flow draw how login works today` | Reflect: reads the code that handles the request, and draws that |
| `... revise: docs/designs/order-flow.html` | Revise: changes that design file |
| `... requirements: docs/prd.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... code: src/orders` | Reads the code you name |
| `... out: docs/designs/order-flow.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| A request that is not built, or a new path to add | Design | Settles each scenario with you, one step at a time |
| A design file, and a change | Revise | Changes only what the change touches |
| Code that handles the request, and no drawing | Reflect | Reads the code. Asks only what the code cannot say |

## Which skill instead

| The question is | Use |
| --- | --- |
| The whole system: its parts and what they talk to | `design-architecture` |
| A process with decisions, where the calls between parts do not matter | `design-flowchart` |
| The nodes and routing inside an agent graph | `design-langgraph` |
| The tables the request reads and writes | `design-database` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say. It opens in any browser, with nothing loaded from the network. One file
holds several scenarios of one subject; a second subject is a second file. What is not decided is listed as open
questions. When you ask, or when an architect writes next: `<name>-request-flow-brief.md` beside it, as Markdown for
an agent to read.

## What it never does

It writes no code, no API specification and no tests. It does not guess: what nobody answered is an open question. It
never overwrites a file, publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. `technical-design-kit.yaml` is optional:
it sets whether a fresh worker makes the design (the default), and on which model and effort.

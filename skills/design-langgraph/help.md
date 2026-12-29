# Help: design-langgraph

**What it does.** Designs a LangGraph graph of agents with you and writes it as one page with a clickable diagram: the
nodes and agents, the state, the edges and routing, the tools, the interrupts, persistence and the flows.

**Use it when** the system is an AI agent or a graph of agents, and the graph has to be settled before it is built.

## How to call it

| You type | What happens |
| --- | --- |
| `/design-langgraph` | Asks which graph, for what, and for the requirements |
| `/design-langgraph the support assistant's graph` | A new design, for the graph you name |
| `/design-langgraph docs/designs/support-agent-design.html` | Revises that design file |

It has no other arguments. It asks where to write the file, and you name the requirements in your words.

## Which one to choose

| You have | Use |
| --- | --- |
| Requirements for an agent, and no design | A new design. Graph code that exists is read as a fact the design starts from |
| A design file, and a change | The path of the design file |
| The services and stores around the agent | `design-architecture` instead |
| A process with no agent in it | `design-flowchart` instead |
| One request across services, message by message | `design-request-flow` instead |
| What the graph stores, as tables | `design-database` instead |
| Several designs and one hub over them | `technical-design-kit` instead |

## What you get

One HTML file, where you say; it suggests `<name>-agent-design.html` in the folder of your planning documents. It opens
in any browser, with nothing loaded from the network. What is not decided is listed in it as open questions. When you
ask, or when an architect writes next: `<name>-agent-brief.md` beside it, as Markdown for an agent to read.

## What it never does

It writes no graph code and no prompt files. It does not guess: what nobody answered is an open question. It never
overwrites a file, publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. `technical-design-kit.yaml` is optional:
it sets whether a fresh worker makes the design (the default), and on which model and effort.

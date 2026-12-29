# Help: design-database

**What it does.** Designs a database with you and writes it as one page with a clickable diagram: every table or
collection with its fields, the relations, keys, indexes, constraints, lifecycle and the queries it serves.

**Use it when** a schema has to be settled before models and migrations are written, changed, or drawn from the code
that exists.

## How to call it

It takes the mode from your words and from `revise:`. When they do not say, it asks.

| You type | What happens |
| --- | --- |
| `/design-database` | Finds the requirements, rules and existing schema, says what it found, and asks which mode |
| `/design-database the orders domain` | The same, for the database or part you name |
| `/design-database draw the schema we have` | Reflect: reads every model and migration, and draws that |
| `... revise: docs/designs/database.html` | Revise: changes that design file, and marks what is new, changed and removed |
| `... requirements: docs/prd.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... schema: app/models migrations` | Reads the models, migrations or SQL files you name |
| `... out: docs/designs/database.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| Requirements, and nothing built, or a new part to add | Design | Settles the schema with you, one step at a time |
| A design file, and a change | Revise | Changes only what the change touches, and adds the steps to the migration plan |
| A schema in code, and no drawing | Reflect | Reads the code. Asks only what the code cannot say |

## Which skill instead

| The question is | Use |
| --- | --- |
| Which services exist, and which one owns which store | `design-architecture` |
| Which calls read and write the tables for one request, in time order | `design-request-flow` |
| The state an agent graph keeps | `design-langgraph` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say. It opens in any browser, with nothing loaded from the network. What is not
decided is listed in it as open questions. When you ask, or when an architect writes next: `<name>-database-brief.md`
beside it, as Markdown for an agent to read.

## What it never does

It writes no models, no migrations and no SQL. It does not guess: what nobody answered is an open question. It puts
no real person's data, credential or connection string in the file. It never overwrites a file, publishes, commits or
pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. It works for any engine.
`technical-design-kit.yaml` is optional: it sets whether a fresh worker makes the design (the default), and on which
model and effort.

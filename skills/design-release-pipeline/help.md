# Help: design-release-pipeline

**What it does.** Designs how a change travels from a commit to production and back out, and writes it as one page:
the pipelines and what starts them, jobs and stages, gates, artifacts, environments and promotion, identities, checks
after a deploy, rollback, and what is done by hand. The page opens on one picture of the route.

**Use it when** the way to production has to be settled before the pipeline files are written, changed, or drawn from
the pipelines that exist.

## How to call it

It takes the mode from your words and from `revise:`. When they do not say, it asks.

| You type | What happens |
| --- | --- |
| `/design-release-pipeline` | Finds the requirements, rules and existing pipeline and deployment code, says what it found, and asks which mode |
| `/design-release-pipeline the API and its schema` | The same, for the system or the parts you name |
| `/design-release-pipeline draw the pipelines we have` | Reflect: reads the pipeline and deployment files, and draws that |
| `... revise: docs/designs/release.html` | Revise: changes that design file |
| `... requirements: docs/prd.md` | Reads the requirements you name, and does not search for them |
| `... rules: AGENTS.md docs/guides` | Reads the repository rules you name |
| `... pipelines: .github/workflows infra` | Reads the pipeline and deployment files you name |
| `... out: docs/designs/release.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| Nothing that delivers yet, or a new part to add | Design | Settles the route with you, one step at a time |
| A design file, and a change | Revise | Changes only what the change touches |
| Pipelines that exist, and no drawing | Reflect | Reads the files. Asks only what the files cannot say |

## Which skill instead

| The question is | Use |
| --- | --- |
| What runs in production: the parts, the network, the boundaries | `design-architecture` |
| A process that is not about delivery | `design-flowchart` |
| One request at run time | `design-request-flow` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say. It opens in any browser, with nothing loaded from the network, and the
picture saves as an image. What is not decided is listed as open questions. When you ask, or when an architect writes
next: `<name>-release-pipeline-brief.md` beside it, as Markdown for an agent to read.

## What it never does

It only reads. It writes no pipeline file, and runs no pipeline, no deploy and no command that touches an environment
or the settings of the CI system. It writes no secret value and asks for none. It does not guess: what nobody
answered is an open question. It never overwrites a file, publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker. A browser, to look at the page. Network access once, when the picture
shows a product's own mark and it has to be fetched from its owner. It works for any CI system and any platform.
`technical-design-kit.yaml` is optional: it sets whether a fresh worker makes the design (the default), and on which
model and effort.

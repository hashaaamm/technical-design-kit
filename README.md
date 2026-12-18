# Technical design kit

A technical diagramming tool for coding agents. It adds a visual layer to your planning before
you build: the agent reads your requirements, your rules and your code, and draws the design as
pages you can open, click through and argue with. It also documents a system that already exists.

Made to run with any coding agent that reads agent skills (a folder with a `SKILL.md`): Claude
Code, Cursor and others. Nothing in it depends on one stack or one vendor.

| Skill | What it makes |
| --- | --- |
| `technical-design-kit` | Proposes which designs a project needs, runs each one in a fresh worker, then builds the hub: one page that frames every design, links what they share by name, and lists open questions and contradictions |
| `design-architecture` | The parts, where they run, what they talk to, the trust boundaries |
| `design-database` | Tables, relations, keys, indexes, queries |
| `design-langgraph` | An agent graph: nodes, state, routing, tools |
| `design-sequence` | Who calls whom, in time order, with failure paths |
| `design-flowchart` | A process: steps, decisions, ends |
| `design-release-pipeline` | How a change travels from a commit to production |

Each skill is a folder with its instructions (`SKILL.md`), the data shape (`schema.md`), a page
template with an example (`template.html`) and a checker (`check_design.py`). The checkers and
the hub builder need only Python 3, no packages. A design is one HTML file with its data inside
it; nothing is fetched when it is opened.

## Install

Claude Code:

```
/plugin marketplace add hashaaamm/technical-design-kit
/plugin install technical-design-kit@technical-design-kit
```

Then ask for a design, or run `/technical-design-kit:technical-design-kit`.

Cursor: the manifest is `.cursor-plugin/plugin.json`; the skills are in `skills/`.

Any other agent: copy the folders in `skills/` to wherever your agent reads skills from, and keep
them side by side, since the hub builder and the verifier find the design skills beside them.

## Settings

`technical-design-kit` makes every design in a fresh sub-agent or session. The mode, model and
effort come from `.claude/skill-config/technical-design-kit.yaml` in the repository being
designed; `skills/technical-design-kit/config.example.yaml` is its shape and its defaults
(sub-agent, `opus`, `medium`).

## Icons in the examples

The example pages embed product marks so the examples look like real designs: AWS Architecture
Icons (aws.amazon.com/architecture/icons) and marks from Simple Icons (simpleicons.org). Each is
named with its source inside the template. They are their owners' trademarks and are not covered
by this repository's licence. The skills fetch a project's own marks fresh; the templates are not
an icon library.

## Licence

MIT, see [LICENSE](LICENSE). The product marks in the example pages are excluded, as above.

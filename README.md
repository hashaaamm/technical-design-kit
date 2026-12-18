# Technical design kit

Agent skills that design a system, or document one that exists, as self-contained HTML pages, and
a hub that shows them on one screen.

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

# Using the technical design kit with BMAD

The kit works on its own, in any project, with any coding agent that reads skills. BMAD (the BMad
Method) is optional. With BMAD, the kit becomes its visual layer: BMAD's agents write the
documents (PRD, UX, architecture, epics and stories), the kit draws the designs as pages people can
open and argue with, and the two stay in step from planning through the build.

Nothing here changes BMAD's own files. The kit reads BMAD's documents and settings, and hooks into
BMAD's agents only through override files in `_bmad/custom/`, which are yours and are written only
when you say yes.

> Written from BMAD's documentation (docs.bmad-method.org) and not yet tried against a real BMAD
> install. The parts that rest on details the docs leave open are marked **unverified**.

## Install

Add the skills, then ask BMAD's own agent, `bmad`, to set the module up:

```
npx skills add hashaaamm/technical-design-kit/skills --skill '*'
```

```
bmad setup design
```

The kit is a BMad module with the code `design`. Its record is `skills/bmod-design/` ("bmod" is
BMAD's name for a module, and `bmod.toml` its manifest; the `bmad-` prefix is reserved for BMAD's
official modules).

Setup asks four questions and keeps the answers in `_bmad/config.toml`:

| Setting | Default | What it sets |
| --- | --- | --- |
| `designs_folder` | `{project-root}/_bmad-output/designs` | Where design pages, the hub and the briefs go |
| `run` | `subagent` | How each design is made: a fresh sub-agent, a separate session, or inline |
| `model` | `opus` | The model a design worker uses |
| `effort` | `medium` | The reasoning effort a design worker uses |

A `technical-design-kit.yaml` at the repository root still wins over these answers, since it can
set one skill apart from the others (see the main README).

## Which comes first

**An AI agent system: design first, then BMAD's architect.** An agent graph (its nodes, state,
routing, tools and the points where a person answers) is settled best as a design, not in prose.

1. PRD with BMAD's product manager.
2. UX with BMAD's UX designer, then `design-ui` to draw the screens from `DESIGN.md` and
   `EXPERIENCE.md`.
3. `design-langgraph` and `design-architecture` together, then `design-database`, then
   `design-request-flow` for the requests that matter, `design-flowchart` for real business
   processes, and a first draft of `design-release-pipeline`. Or ask `technical-design-kit` to
   propose and run them in order.
4. The hub (`technical-design-kit`): it cross-checks the designs and lists open questions and
   contradictions. Settle those first.
5. The kit's brief, handed to BMAD's architect (below). The architect writes the architecture
   spine around the designs and sends gaps back.
6. Epics and stories with BMAD's product owner.

**Any other system: BMAD first, then draw.** BMAD writes the PRD, UX and architecture; the design
skills draw from those documents (they find them under BMAD's output folder) and the hub checks
that they agree.

## Handing the designs to BMAD's architect

Make the kit's brief, beside the hub:

```
python3 -I <skills folder>/technical-design-kit/brief_kit.py <hub file> -o <name>-design-brief.md
```

It is one Markdown file for an agent to read: how to use it, a form for sending a gap back, the
designs, what the cross-check found, the names several designs share and which design owns each,
every open question, then each design's own brief. Each design skill also has its own `brief.py`
for a single design.

To have the architect (`bmad-agent-architect`) read it in every session, add it to the
architect's persistent facts, in `_bmad/custom/bmad-agent-architect.toml`:

```toml
[agent]
persistent_facts = ["file:{project-root}/_bmad-output/designs/<name>-design-brief.md"]
```

**Unverified:** the table the key sits under. BMAD's docs name `persistent_facts` for agents but do
not show this file in full; check it against the architect's own `customize.toml`, or let
`/bmad-customize` write it.

The brief tells the architect to cite the designs' names, to decide what they leave open
(non-functional requirements, security, observability, technology choices, cost, risks, the split
into epics), and not to restate or redesign what they settle.

## Gaps go back to the designs

The architect writes each gap in the brief's form:

```
Design: <design file> · Kind: <its kind> · About: <the name as the design writes it>
Gap: <what is missing, contradicts, or should change>
Why: <the requirement, constraint or decision it comes from>
Blocks: <what in the architecture waits for it>
```

Give each to that design's skill (it revises the design: an open question first, a change once you
answer), then rebuild the hub and the brief. The designs stay the source of truth; the brief and
the hub are generated from them and never edited.

## Keeping the designs current during the build

When an epic, a story, a build or a code review changes something a design settles, run
`technical-design-kit` in its **Sync** mode with the change (a diff, a pull request or a story). It
finds the designs the change touches, updates them from what was built, asks you about anything
that contradicts a decision, and rebuilds the hub and the brief.

To have BMAD ask for it after every build, add a rule to `_bmad/custom/rules.toml`:

```toml
[[rules]]
id = "design-kit-sync"
match = "bmad-build*"

[rules.workflow]
on_complete = "If this work changed something the designs in _bmad-output/designs settle (a service, a table, an agent, a request, a process, the pipeline, a screen), run the technical-design-kit skill in its Sync mode with this change."
```

Add the same rule with `match = "bmad-code-review"` to run it after reviews too. **Unverified:**
that `on_complete` applies to BMAD's build skills as matched here.

## Without BMAD

Everything above works without BMAD, by hand or through your agent:

- The designs, the hub and the briefs are the same; give the brief to whoever writes the
  architecture (a tech lead, another planning tool).
- Settings come from `technical-design-kit.yaml` only.
- For the Sync mode after every change, put the same sentence as the rule above in the repository's
  own agent instructions (`AGENTS.md` or `CLAUDE.md`).

## Still to check in a real BMAD install

- That `bmad setup design` accepts the skill name `technical-design-kit` (BMAD names a module's
  skills after its code; this one predates the module).
- The file names BMAD's architect and product owner write, so the skills find them without being
  told.
- The format of an agent menu shortcut, to add a "draw it" entry to the architect's and UX
  designer's menus.
- The two **unverified** points above.

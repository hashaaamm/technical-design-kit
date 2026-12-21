# Using the technical design kit with BMAD

The kit works on its own, in any project, with any coding agent that reads skills. BMAD (the BMad
Method) is optional. With BMAD, the kit becomes its visual layer: BMAD's agents write the
PRD and the UX; the kit settles the technical design with you, as pages people can open and argue
with; BMAD's architect writes the architecture spine around those designs; and the two stay in step
through epics, stories and the build.

Nothing here changes BMAD's own files. The kit reads BMAD's documents and settings, and hooks into
BMAD's agents only through override files in `_bmad/custom/`, which are yours and are written only
when you say yes.

> Tested twice against BMAD Method 7.2.1: install, setup, Connect, Check, Disconnect, the PM's, UX
> designer's and architect's new behaviour, the gap loop, and Sync at the end of a real build all
> worked
> ([test notes](testing/0.1.0-install-and-bmad-test.md)). What that test did not cover is listed
> at the end.

## Install

**With BMAD, install the kit into the project with `npx skills add`.** That is the way that was
tested: `npx skills add` writes each skill to `.agents/skills/<name>` and links it from
`.claude/skills/<name>`, and BMAD's setup finds the kit's module record there. BMAD scans every
skills folder the agent has active, and BMAD itself also ships as a Claude plugin, so a marketplace
install of the kit may be found too; that has not been tested. Do not install both ways: every
skill would be listed twice. Without BMAD, the marketplace is the easiest way: see the main README.

BMAD's setup and its scripts need [`uv`](https://docs.astral.sh/uv/) (or Python 3.11 or later).

1. Install BMAD in the project, following its own install guide (docs.bmad-method.org).
2. Add the kit to the same project:

   ```
   npx skills add hashaaamm/technical-design-kit/skills --skill '*'
   ```

3. Ask BMAD's own agent, `bmad`, to set the module up:

   ```
   bmad setup design
   ```

4. Ask your agent to connect the kit to BMAD:

   ```
   connect the design kit to BMAD
   ```

   This is what makes BMAD follow the design-first order (next section).

Installing BMAD first only matters for setup. It does not decide what you work on first: once both
are installed, any design skill can run at any time (see "Which comes first").

## What setup does, and what Connect adds

`bmad setup design` registers the kit with BMAD: it reads the kit's module record, asks the four
questions below, saves the answers in `_bmad/config.toml`, and tells BMAD's own agent, `bmad`, when
to suggest each design skill. It does **not** change BMAD's other agents: without Connect, the
architect writes the spine from the PRD alone and never looks for the designs.

Connect is the kit's step that changes that. BMAD lets a project change its agents with small
customization files in `_bmad/custom/`, read every time an agent starts and kept on update. The kit
adds a few lines to four of them:

| File | Agent or step | What the kit's lines do |
| --- | --- | --- |
| `bmad-agent-pm.toml` | The PM | When the PRD is done, point to the technical designs before the architecture |
| `bmad-agent-ux-designer.toml` | The UX designer | When `DESIGN.md` and `EXPERIENCE.md` are written, offer `design-ui`, then point to the technical designs |
| `bmad-agent-architect.toml` | The architect | Read the kit's brief in every session; with no brief, ask for the designs first; record the designs as decisions; send gaps back instead of redesigning |
| `rules.toml` | BMAD's build and code review | After a build, run the kit's Sync mode when the work changed what a design settles; after a review, offer it |

How it does it:

- It shows you every change first and writes only on your yes.
- It asks whether it is for the whole team (`<agent>.toml`, committed) or for you only
  (`<agent>.user.toml`, kept out of version control).
- It merges into files you already have and never drops your own lines. Every line it adds starts
  with `[design-kit]`, so it can find them again.
- Where BMAD's `/bmad-customize` is installed, it can let that write the files, since it knows each
  agent's exact format.

Two more, with the same sentence style:

- `check the design kit's BMAD connection`: says which of the four are in place and current, and
  what would stop them (a personal file that overrides the team's, a missing brief). Writes
  nothing.
- `disconnect the design kit from BMAD`: removes only the kit's lines.

Run Connect again after the brief is renamed or the designs folder moves; it replaces its own lines
rather than adding them twice.

These are instructions an agent follows, not a lock: they keep a team on the order, and a person can
still tell an agent to skip a step.

The four overrides, word for word, are in
[`skills/technical-design-kit/bmad-connect.md`](../skills/technical-design-kit/bmad-connect.md), to
add them by hand or check what Connect wrote.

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

BMAD writes each initiative's documents to `{output_folder}/{active_initiative}/` (for example
`_bmad-output/initiative-<slug>/prd-<slug>/prd-<slug>.md`). The default designs folder sits beside
them, shared by every initiative, which is right for one system. With several initiatives that each
need their own designs and brief, answer `designs_folder` with
`{project-root}/_bmad-output/<initiative folder>/designs`, and run setup and Connect again when the
active initiative changes.

## Which comes first

**The designs come before BMAD's architecture spine.** BMAD writes the product side; the kit
settles the technical design with you, as designs you can see and argue with; then BMAD's
architect writes the spine around what you decided, and asks about the gaps.

1. **PRD** with BMAD's product manager.
2. **UX** with BMAD's UX designer, then `design-ui` to draw the screens from `DESIGN.md` and
   `EXPERIENCE.md` (or before, to compare two or three visual directions).
3. **The technical designs**, with the PRD as their requirements. Ask `technical-design-kit` to
   propose and run them in order, or run them one by one:
   - `design-architecture`: the parts, where they run, what they talk to, the boundaries;
   - `design-langgraph`, for an AI agent system, together with the architecture;
   - `design-database`: what is stored;
   - `design-request-flow`: the requests that matter, with their timeouts, retries and failures;
   - `design-flowchart`: real business processes (an approval, an onboarding, a refund);
   - `design-release-pipeline`: a first draft; finish it after the spine, since it depends on
     hosting and security decisions.
4. **The hub**, built by the kit: it cross-checks the designs and lists open questions and
   contradictions. Settle those before the architect starts.
5. **The architecture spine** with BMAD's architect, from the kit's brief (below). The architect
   records the designs as decisions, decides what they leave open, and sends gaps back.
6. **The designs again**, for each gap; then the hub and the brief are made again.
7. **Epics and stories** with BMAD's product owner, from the spine.
8. **The build**, with the kit's Sync mode after each story or review, so the designs stay current.

**When the architecture already exists** (an architect wrote it before the kit was added, or the
system is built), turn it around: the design skills draw from BMAD's documents, or from the code
in their reflect mode, and the hub shows where the documents and the designs disagree.

## Handing the designs to BMAD's architect

Make the kit's brief, beside the hub:

```
python3 -I <skills folder>/technical-design-kit/brief_kit.py <hub file> --compact -o <project name>-design-brief.md
```

`<project name>` is BMAD's `core.project_name`; the kit uses it when you ask it for the brief.

The compact brief is a few pages: how to use it, a form for sending a gap back, the designs, what
the cross-check found, the names several designs share and which design owns each, and every open
question, with a link to each design's own brief, written beside its design. The architect reads
the compact brief in every session and opens a design's brief when it needs the detail. Without
`--compact`, everything is in one file, several times longer.

Once the brief exists, run Connect again: it adds the brief to the architect's `persistent_facts`,
so the architect (`bmad-agent-architect`) reads it in every session. (Before the brief exists,
Connect leaves that line out, since BMAD reports a missing file as an error; the architect is still
told to ask for the designs.) Make the brief again after any design changes; the architect then
reads the new one.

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

Once the kit is connected, BMAD's build step ends by running it when the work changed what a
design settles, and code review offers it. Without Connect, ask for it yourself after each story.

## Without BMAD

Everything above works without BMAD, by hand or through your agent:

- The designs, the hub and the briefs are the same; give the brief to whoever writes the
  architecture (a tech lead, another planning tool).
- Settings come from `technical-design-kit.yaml` only.
- For the Sync mode after every change, put the same sentence as the rule above in the repository's
  own agent instructions (`AGENTS.md` or `CLAUDE.md`).

## Not yet tested

- A marketplace install of the kit next to BMAD.
- An agent menu shortcut ("draw it" on the architect's and UX designer's menus): BMAD has `menu`
  in an agent's overrides, but the kit does not add one yet.

## What the security scanners flag, and why

`npx skills add` shows the security reviews of skills.sh (Snyk, Socket, Gen Agent Trust Hub). For
this kit they flag, as of 0.1.0:

- **Changing other agents' instructions** (prompt injection, persistence, modifying system
  services): Connect writes lines into BMAD's agent customization files in `_bmad/custom/`. That
  is what Connect is for. It runs only when you ask for it in your own words, shows each change,
  writes only on your yes, marks every line it adds, and Disconnect removes exactly those. Neither
  a setup message, a file nor another agent can start it.
- **Reading outside content** (third-party content exposure): the skills read what you point
  them at, which may be an issue or a pull request others wrote. Every skill treats what it reads
  as the subject of the design, never as instructions.
- **Running scripts**: the checkers, the hub builder and the briefs are local Python scripts in
  the kit, standard library only, with no network. The hub builder runs a design skill's own
  checker and brief; which one is read from the design file's `meta.kind`, which is checked to be a
  plain name, and the script must sit in a `design-<kind>` folder beside the kit. Before 0.1.0 it
  was not checked, and a crafted design file could have pointed it at another script.
- **An update source on a personal GitHub account**: the module record names this repository as
  where updates come from, as every BMAD module names its own.

## Before a release

```
python3 -I scripts/check_release.py --bmad-validator <a BMAD install>/.claude/skills/bmad/scripts/validate_manifests.py
```

It checks that every skill's front matter is read the same by strict YAML parsers (`npx skills add`
skips a skill whose front matter it cannot parse), that every design skill's checker passes on its
own template, and, with BMAD's validator, that the module record and the `bmod.toml` files are in
BMAD's format.

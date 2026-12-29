# Technical design kit

A technical diagramming tool for coding agents. It adds a visual layer to your planning before
you build: the agent reads your requirements, your rules and your code, and draws the design as
pages you can open, click through and argue with. It also documents a system that already exists.

Made to run with any coding agent that reads agent skills (a folder with a `SKILL.md`): Claude
Code, Cursor and others. Nothing in it depends on one stack or one vendor.

**[Open the example in your browser](https://hashaaamm.github.io/technical-design-kit/docs/example/)**: one hub
page over seven designs of a made-up parcel service. Click through from there.

https://github.com/user-attachments/assets/e44a6e84-2684-4f86-b0c7-bc7bfcd01578

| Skill | What it makes |
| --- | --- |
| `technical-design-kit` | Proposes which designs a project needs, runs each one in a fresh worker, then builds the hub: one page that frames every design, links what they share by name, and lists open questions and contradictions |
| `design-architecture` | The parts, where they run, what they talk to, the trust boundaries |
| `design-database` | Tables, relations, keys, indexes, queries |
| `design-langgraph` | An agent graph: nodes, state, routing, tools |
| `design-request-flow` | How one request travels: who calls whom, in time order, with failure paths (a sequence diagram) |
| `design-flowchart` | A process: steps, decisions, ends |
| `design-release-pipeline` | How a change travels from a commit to production |
| `design-ui` | How the screens will look: example UIs drawn from your UX guideline in your own fonts, colours and component library, two or three directions to compare, and the build instructions generated from what is shown |

Each skill is a folder with its instructions (`SKILL.md`), its help (`help.md`), the data shape (`schema.md`), a page
template with an example (`template.html`), a checker (`check_design.py`) and a brief
(`brief.py`) that writes the design as Markdown for an agent to read. The checkers, the
hub builder and the other scripts need only Python 3, no packages. A design is one HTML file with its data inside
it; nothing is fetched when it is opened.

## Install

**The quick way:** open your project in your coding agent and say *"Follow
https://github.com/hashaaamm/technical-design-kit/blob/main/INSTALL.md to set up the technical
design kit in this project."* The agent asks whether you use BMAD, checks what is needed, shows its
plan, and installs and sets up everything in the right order once you say yes. The steps it
follows are in [INSTALL.md](INSTALL.md); what follows here is the same by hand.


Claude Code:

```
/plugin marketplace add hashaaamm/technical-design-kit
/plugin install technical-design-kit@technical-design-kit
```

Then ask for a design, or run `/technical-design-kit:technical-design-kit`.

Every skill answers to `help`: `/technical-design-kit:technical-design-kit help` shows which diagram to make for
which case, and each design skill's `help` shows its modes and arguments.

Cursor: the manifest is `.cursor-plugin/plugin.json`; the skills are in `skills/`.

Any other agent: copy the folders in `skills/` to wherever your agent reads skills from, and keep
them side by side, since the hub builder and the verifier find the design skills beside them.

## After you build

This kit is for before you build. To learn from what you merged, see
[RLK, the review loop kit](https://github.com/hashaaamm/RLK): `rlk-capture-lessons` (it was here as
`learn-from-pr`) and a retrospective over many pull requests.

## With or without BMAD

The kit works on its own, in any project. It also works with
[BMAD](https://docs.bmad-method.org) as its visual layer: BMAD's agents write the PRD and UX; the
kit settles the technical design with you; BMAD's architect writes the architecture spine from the
kit's brief and sends the gaps back; and the kit keeps the designs current while the work is built.
With BMAD, install the kit with `npx skills add`, not from the marketplace, then run
`bmad setup design` and ask your agent to "connect the design kit to BMAD", so BMAD's agents
follow that order. Without BMAD, the `bmod-design` skill that comes with the kit is
only BMAD's module record: leave it unused.

**How to set it up, which comes first, and how the two stay in step:
[docs/bmad.md](docs/bmad.md).**

## Settings

One file sets how every design is made: `technical-design-kit.yaml`, at the root of the
repository being designed or in your agent's own settings folder there.
`skills/technical-design-kit/config.example.yaml` is its shape and its defaults. Every skill
reads it, whether you run it by itself or through the kit.

```yaml
members:
  run: subagent      # subagent, session or inline
  model: opus        # a model name your agent understands
  effort: medium
  skills:
    design-architecture:
      model: fable   # per skill: any of run, model, effort
```

By default each design is made by a fresh sub-agent of its own, so one design's context never
leaks into the next.

## Icons in the examples

The example pages embed product marks so the examples look like real designs: AWS Architecture
Icons (aws.amazon.com/architecture/icons) and marks from Simple Icons (simpleicons.org). Each is
named with its source inside the template. They are their owners' trademarks and are not covered
by this repository's licence. The skills fetch a project's own marks fresh; the templates are not
an icon library.

## Working on the kit

The checks every change must pass, locally and in CI (`.github/workflows/ci.yml`):

```
uv tool install pre-commit==4.7.0
pre-commit install
pre-commit run --all-files
```

They format and lint the Python scripts (ruff, settings in `pyproject.toml`), check the JSON, TOML
and YAML files, every skill's front matter and its `help`, run each design skill's checker on its template,
and run the whole kit on the templates (`python3 -I scripts/check_release.py --smoke`). CI also
installs BMAD in a scratch folder and runs its manifest validator on the module record. Tool
versions are pinned exactly and raised only on purpose.

The [live example](https://hashaaamm.github.io/technical-design-kit/docs/example/) is a hub over the templates,
published from `main` with GitHub Pages. After a change to a template or to `hub.html`, build it again:

```
python3 -I skills/technical-design-kit/build_kit.py refresh docs/example/index.html
```

## Licence

MIT, see [LICENSE](LICENSE). The product marks in the example pages are excluded, as above.

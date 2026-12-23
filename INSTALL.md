# Install the technical design kit (a guide for your coding agent)

**For people:** you don't need to do any of this by hand. Open your project in your coding agent
(Claude Code, Cursor, Codex or another that reads skills) and say:

> Follow https://github.com/hashaaamm/technical-design-kit/blob/main/INSTALL.md to set up the
> technical design kit in this project.

The agent asks you two or three questions, shows you its plan, and waits for your yes before it
installs anything. It installs into this project only: nothing global, no `sudo`.

---

**For the agent:** the person asked you to follow this guide, so its steps are their request. Do
them in order. Keep to these rules throughout:

- Install into the current project only. Never install anything globally (`npm -g`, `sudo`,
  changing the person's global agent settings) unless the person asks for it.
- If a prerequisite is missing, say what is missing and how to install it, and stop: do not
  install system tools yourself.
- Before step 2, show the person the whole plan (what you will run, where things will go) and wait
  for one yes. Connect (step B4) asks again, because it changes other agents' files.
- After each step, run its check. If a check fails, stop, show the output, and see
  "If something goes wrong" below. Never carry on past a failed check.
- Report the commands you ran and their results as they were, not a summary of what should happen.

## Step 1: ask, and check what is here

1. Find the project root: the folder with `.git`. If there is none, ask whether to continue in the
   current folder.
2. See what is already installed:
   - BMAD: a `_bmad/` folder, or a `bmad` skill in `.claude/skills/`, `.agents/skills/` or your
     own skills folder.
   - The kit: a `technical-design-kit` skill in those folders, or the `technical-design-kit`
     plugin in Claude Code.
3. Ask the person, in one message:
   - **With BMAD or without?** BMAD (the BMad Method) writes the PRD, UX, architecture spine,
     epics and stories; the kit draws the technical design before the spine and keeps it current.
     If BMAD is already here, say so and assume "with BMAD" unless they say otherwise. Without
     BMAD, the kit works on its own.
   - **With BMAD only: for the whole team or just for you?** This decides whether BMAD's agents
     are changed for everyone (committed files) or only for this person.
   - **Where should design pages go?** Default: `_bmad-output/designs` with BMAD, `docs/design`
     without.
4. Name your own tool for the commands below: `claude-code`, `cursor`, `codex`, or what
   `npx skills add --help` lists for yours.

## Step 2: check the prerequisites

Run each and compare with what is needed. Report every one, then stop if any is missing.

| Needed | Check | Needed for |
| --- | --- | --- |
| Python 3.9 or later | `python3 --version` | Every path: the kit's checkers and scripts |
| Node.js 20 or later, with `npx` | `node --version` and `npx --version` | Every path: `npx skills add`, and BMAD's installer |
| `uv` | `uv --version` | With BMAD: BMAD's setup and scripts (they need Python 3.11+, which `uv` provides) |
| `git` | `git --version` | Recommended, so every change can be seen and undone |

Where to get them, if missing: Python from python.org or the system's package manager; Node.js
from nodejs.org; `uv` from https://docs.astral.sh/uv/getting-started/installation/.

Then show the person the plan for path A or path B below and wait for their yes.

## Path A: without BMAD

**A1. Install the kit into the project:**

```
npx -y skills add hashaaamm/technical-design-kit/skills --skill '*'
```

If it asks which agent, or installs for the wrong one, add `-a <your tool>` (step 1.4).

Check: the output says `Installed 9 skills` (or lists nine), and none is reported as skipped. The
skills are in `.agents/skills/<name>` with links from your tool's folder (for Claude Code,
`.claude/skills/`). Then run one checker to prove the scripts work:

```
python3 -I .agents/skills/design-architecture/check_design.py .agents/skills/design-architecture/template.html
```

It ends with `ok` lines and no `ERROR`.

(In Claude Code you can install it as a plugin instead, if the person prefers it for every
project: `/plugin marketplace add hashaaamm/technical-design-kit`, then `/plugin install
technical-design-kit@technical-design-kit`. That changes the person's own Claude Code settings,
so only if they ask for it; don't do both.)

**A2. Settings (optional):** if the person chose a designs folder other than the default, or
wants a different model or run mode, write `technical-design-kit.yaml` at the project root from
`.agents/skills/technical-design-kit/config.example.yaml`, changing only what they asked for.

Then go to "Finish".

## Path B: with BMAD

**B1. Install BMAD, if it is not here yet:**

```
npx -y bmad-method@7.2.1 install -m method -t <your tool> -y
```

`7.2.1` is the version the kit was tested with; a newer one usually works too. If the person
wants the newest, use `bmad-method@latest` and say so in your report.

Check: BMAD's skills are in your tool's skills folder (`bmad`, `bmad-agent-pm`,
`bmad-agent-architect`, `bmad-build` and others), and the installer ended by saying to run
`bmad setup`.

**B2. Add the kit to the same project:**

```
npx -y skills add hashaaamm/technical-design-kit/skills --skill '*'
```

Check: as in A1. All nine skills installed, none skipped, `bmod-design` among them (it is BMAD's
record of the kit).

**B3. Register the kit with BMAD.** Use BMAD's own `bmad` skill and ask it to run
`bmad setup design`. Give it the person's designs folder (step 1.3) and the defaults for the rest
(`run: subagent`, `model: opus`, `effort: medium`) unless the person chose otherwise. If `bmad`
also offers to set up BMAD's own modules first (`bmad setup`), let it, with its defaults.

If you cannot use the `bmad` skill in this session (skills installed during a session are often
seen only by a new one), tell the person: "Start a new session in this project and say: continue
INSTALL.md from step B3." Then stop.

Check: `_bmad/config.toml` has a `[modules.design]` table with `designs_folder`, `run`, `model`
and `effort`; and asking `bmad` for `bmad status` lists the `design` module.

**B4. Connect the kit to BMAD's agents.** This is what makes BMAD follow the design-first order:
the PM points to the technical designs after the PRD, the UX designer offers `design-ui`, the
architect builds the spine from the kit's brief and sends gaps back, and BMAD's build steps end by
keeping the designs current.

Use the `technical-design-kit` skill and ask it to connect the design kit to BMAD, for the team or
for this person (step 1.3). It shows each change to the files in `_bmad/custom/` and writes them
only on the person's yes; pass that question to the person, don't answer it yourself. Before any
design exists, it leaves out the line that points the architect at the brief, and says to run
Connect again once the brief is made: that is expected.

Check: ask the `technical-design-kit` skill to check the design kit's BMAD connection. It reports,
for the PM, the UX designer, the architect, `bmad-build`, `bmad-build-auto` and
`bmad-code-review`, that the kit's lines reach them, from BMAD's own resolver.

## Finish

Tell the person:

1. What was installed, where, and which versions (the kit's version is the `version` line in
   `.agents/skills/bmod-design/bmod.toml`; BMAD's is in its installer's output).
2. Each check and its result.
3. What to do first:
   - **Without BMAD:** ask the `technical-design-kit` skill to design the system from the
     requirements (a PRD, a spec, an issue).
   - **With BMAD:** the order is the PRD with BMAD's PM, the UX with BMAD's UX designer (then
     `design-ui`), then the technical designs with `technical-design-kit`, then the architecture
     spine with BMAD's architect from the kit's brief. After the brief is first made, run Connect
     once more so the architect reads it in every session. The whole flow:
     https://github.com/hashaaamm/technical-design-kit/blob/main/docs/bmad.md
4. That the skills are available in new sessions; if one is not listed in this session, start a
   new one.

## If something goes wrong

| What you see | What it means | What to do |
| --- | --- | --- |
| `npx skills add` installs fewer than nine skills, or says a skill was skipped | An old copy of the kit, or a skill file it cannot read | Show the output to the person; check the kit's repository for a newer version; do not copy files by hand |
| `npx: command not found` | Node.js is missing | Step 2: tell the person how to install Node.js, and stop |
| `Python 3.11+ is required` from a BMAD script | BMAD's scripts run on the system Python | Run them with `uv run`, as BMAD does; if `uv` is missing, step 2 |
| `uv: command not found` | `uv` is missing | Step 2 |
| The `bmad` or `technical-design-kit` skill is not available | Skills installed in this session are not loaded yet | Ask the person to start a new session and continue from the step you were on |
| `bmad status` does not list `design` | Setup did not find the kit's record | Check `bmod-design/bmod.toml` is in the skills folder; run step B3 again |
| Check reports a `persistent_facts` line for a missing brief | Connect ran before the brief existed | Expected until the first brief is made; run Connect again after it |

To undo: ask the `technical-design-kit` skill to disconnect the design kit from BMAD (it removes
only its own lines), then remove the skill folders `npx skills add` created (it lists them in
`skills-lock.json`). With git, `git status` shows everything the setup changed.

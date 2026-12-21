# The BMAD overrides the kit adds

What step 9 of [`SKILL.md`](SKILL.md) writes, in a project set up with BMAD. Each is a BMAD
customization file under `_bmad/custom/`: BMAD reads it every time the agent or workflow starts,
keeps it on update, and never deletes it. The kit's lines are how BMAD's agents learn the
design-first order:

1. PRD (`bmad-agent-pm`), then UX (`bmad-agent-ux-designer`) and the screens (`design-ui`);
2. the technical designs (`technical-design-kit`);
3. the architecture spine (`bmad-agent-architect`), from the kit's brief, with gaps sent back;
4. epics and stories, and the build, with the kit's Sync mode after each change.

Every line the kit adds starts with `[design-kit]`, and its rule has the id `design-kit-sync`, so
Check finds them and Disconnect removes them and nothing else.

Fill in before writing: `<designs>` is the designs folder (`modules.design.designs_folder`, with
`{project-root}` kept as BMAD writes it), `<brief>` the kit brief's file name (`<name>-design-brief.md`,
made in step 7; if there is none yet, the name it will have).

## 1. The PM: `_bmad/custom/bmad-agent-pm.toml`

```toml
[agent]
activation_steps_append = [
  "[design-kit] When the PRD is done, tell the person the next step is the technical designs with the technical-design-kit skill (after the UX, if there is a UX step), before the architect writes the architecture spine.",
]
```

## 2. The UX designer: `_bmad/custom/bmad-agent-ux-designer.toml`

```toml
[agent]
activation_steps_append = [
  "[design-kit] When DESIGN.md and EXPERIENCE.md are written, offer to draw the screens with the design-ui skill, and say that the technical designs with the technical-design-kit skill come next.",
]
```

## 3. The architect: `_bmad/custom/bmad-agent-architect.toml`

```toml
[agent]
persistent_facts = ["file:<designs>/<brief>"]
activation_steps_prepend = [
  "[design-kit] Before writing or changing the architecture spine, read the design brief in <designs>/<brief>. If it does not exist, stop and ask the person to make the technical designs with the technical-design-kit skill first, unless they say to go on without them.",
  "[design-kit] Record each design as a decision that cites the design and its names exactly as written. Decide what the designs leave open. Do not redesign what they settle: send each gap back in the brief's gap form, and keep it in the architecture as an open question that names the design until the design is revised.",
]
```

`persistent_facts` loads the brief into every session, so the architect works from it even when the
first step is skipped.

## 4. The build and review steps: `_bmad/custom/rules.toml`

```toml
[[rules]]
id = "design-kit-sync"
match = "bmad-build*"

[rules.workflow]
on_complete = "[design-kit] If this work changed something the designs in <designs> settle (a service, a table, an agent, a request, a process, the pipeline, a screen), run the technical-design-kit skill in its Sync mode with this change."

[[rules]]
id = "design-kit-sync-review"
match = "bmad-code-review"

[rules.workflow]
on_complete = "[design-kit] If the reviewed change touches something the designs in <designs> settle, say so, and offer to run the technical-design-kit skill in its Sync mode with it."
```

## What is documented, and what is not

BMAD's documentation (docs.bmad-method.org, "Customize BMad" and "Configuration") names the files
(`_bmad/custom/<skill>.toml` for the team, `<skill>.user.toml` for one person, `rules.toml` across
skills), the keys (`activation_steps_prepend`, `activation_steps_append`, `persistent_facts`,
`on_complete`) and how they merge: a scalar replaces, a list appends, a keyed table replaces by its
`id`. It shows `rules.toml` in full. It does not show an agent's own override file in full, so the
`[agent]` table in 1 to 3 is the likely shape, not a confirmed one: where `/bmad-customize` is
installed, let it write them, giving it the lines above. And these are instructions to an agent,
not a lock: they guide the order, and a person can still tell an agent to skip a step.

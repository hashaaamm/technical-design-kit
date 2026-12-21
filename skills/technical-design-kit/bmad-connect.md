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
`{project-root}` kept as BMAD writes it, which BMAD fills in for a `file:` fact); `<designs-relative>`
is the same folder written from the project root, without `{project-root}` (for example
`_bmad-output/designs`), since BMAD does not fill it in inside an `on_complete` sentence; `<brief>` the kit's compact brief,
`<core.project_name>-design-brief.md` (step 7). Leave the architect's `persistent_facts` line out
until the brief exists: BMAD's check reports a `file:` fact that points at nothing as an error.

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
on_complete = "[design-kit] If this work changed something the designs in <designs-relative> settle (a service, a table, an agent, a request, a process, the pipeline, a screen), run the technical-design-kit skill in its Sync mode with this change."

[[rules]]
id = "design-kit-sync-review"
match = "bmad-code-review"

[rules.workflow]
on_complete = "[design-kit] If the reviewed change touches something the designs in <designs-relative> settle, say so, and offer to run the technical-design-kit skill in its Sync mode with it."
```

## What a real BMAD install confirmed

Tested against BMAD Method 7.2.1 (see `docs/testing/0.1.0-install-and-bmad-test.md` in the kit's
repository):

- Agents read `_bmad/custom/<skill>.toml` (team) and `<skill>.user.toml` (personal) under
  `[agent]`; `activation_steps_prepend`, `activation_steps_append` and `persistent_facts` are
  lists and append to the agent's own; a scalar replaces.
- `bmad-build`, `bmad-build-auto`, `bmad-code-review` and `bmad-facilitate` read `[workflow]`,
  whose `on_complete` is a single value. The `design-kit-sync` rule above reached `bmad-build`
  and `bmad-build-auto`, and the review rule reached `bmad-code-review`.
- Precedence, lowest first: the skill's own `customize.toml`, `rules.toml`, `<skill>.toml`,
  `rules.user.toml`, `<skill>.user.toml`. So a team's own `on_complete` on a build skill wins over
  the kit's rule (Connect step 4).
- `uv run _bmad/scripts/resolve_customization.py --skill <skill folder> --project-root . --check`
  shows what an agent gets, and reports problems such as a `file:` fact that points at nothing.
- With these lines, the PM pointed to the technical designs at the end of the PRD; the architect,
  with no brief, stopped and asked; with the brief, it recorded the designs as decisions by their
  names and sent gaps in the brief's form.

A second test confirmed the rest in real runs: the UX designer ended a UX session by offering
`design-ui` and then the technical designs, and a real `bmad-build` of a small story ended by
running the kit's Sync. These are instructions to an agent, not a lock: a person can still tell an
agent to skip a step.

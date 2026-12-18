---
name: design-ui
description: Use when a person asks to see how a product's screens will look before they are built, to turn UX decisions they already have (a UX or design guideline, a design-system or brand document, a spec, design tokens or a theme file, a component library's own guideline, or a feel described in chat) into real-looking screens, to compare two or three visual directions, or to hand a team the exact look to build. Reads those sources, never invents UX principles, and writes one self-contained HTML file: the palette with its contrast checked, the type, the components, every screen in its states inside device frames, the directions side by side, and the build hand-off (CSS variables, the library's theme config, fonts, component rules) generated from the same data. Works with any component library or none. Writes no application code.
argument-hint: "[what to show, e.g. the operator screens] [ux: <paths>] [library: <name>] [screens: <list>] [revise: <design file>] [out: <path>]"
---

# Show how the screens will look

What to show, and what to read: $ARGUMENTS

This skill is a **visualizer, not a planner**. The person already has UX decisions somewhere; it
reads them and writes **one HTML file** that shows how the product's screens will look: real
screens in the project's own fonts, colours, radius, density and feel, in the idiom of its
component library. Where the sources are silent it proposes, marks the proposal, and lists it as an
open question. It offers **directions**: two or three alternative looks for the same screens, to
compare and choose from. And it ends with the **hand-off**: whatever look is shown is also written
out as the build instructions, so the team builds exactly what it saw. The picture and the
instructions come from the same data, so they cannot drift.

The file is a copy of [`template.html`](template.html) whose JSON block holds the design and whose
build section holds the decisions and open questions. The page draws six views from the JSON
(Overview, Look, Components, Screens, Compare, Hand-off) in light and dark themes, with nothing
loaded from the network. That file is the design's single source of truth: no Markdown copy, no
generator, nothing else to keep in step. [`schema.md`](schema.md) is the JSON's schema, and
[`check_design.py`](check_design.py) checks a file against it.

It assumes nothing about the project: not the planning method, not the coding agent, not the
component library. The skill ends at that file, checked. It writes no application code, no theme
file and no other document, commits nothing and publishes nothing unless the person asks.

## How it runs

Before anything else, read the settings file every design skill shares, `technical-design-kit.yaml`:
at the repository root, or in the agent's own settings folder there (for example
`.claude/skill-config/`)
([`config.example.yaml`](../technical-design-kit/config.example.yaml) is its shape). Take `run`,
`model` and `effort` from `members.skills.design-ui`, and what that leaves out from `members`. No
file, or no key, means `subagent`, `opus` and `medium`. `model` and `effort` are names the
agent in use understands; with an agent that has no such model, use its strongest and say so. What the person says in the conversation
wins over the file.

- `run: subagent` or `session`: this design is made by a fresh sub-agent or session started for
  it, on that model and effort, with these instructions and the inputs as its brief. If you are
  already that worker (the kit skill or a person started you for this one design), carry on here.
- `run: inline`: make it in this session. A skill cannot change this session's model or effort:
  if they differ from the file, say so once and go on.

## Three ways to run it

| Mode | When | What differs |
| --- | --- | --- |
| **Show** | UX decisions exist in documents, code or the conversation | Steps 1 to 7 |
| **Revise** | A design file exists and something changes | Step 8 |
| **Reflect** | The UI is built and its look was never written down | Step 1 reads the code's theme and components as the source; the screens are drawn as they are, and what differs from the documents goes in "Document updates needed" |

## 1. Find the inputs

1. **The subject.** From the arguments, or ask: which product, which screens, for whom.
2. **The look and the behaviour**: whatever in the repository, or in the conversation, states how
   the product looks and behaves. Search for it; the person names what you cannot find. It can be,
   for example:
   - a UX or design guideline, or a design-system or brand document, in a plain docs folder;
   - the UX files of a planning framework (BMAD's `DESIGN.md` for the look and `EXPERIENCE.md` for
     the behaviour), or a spec-driven workflow's spec files;
   - design tokens or a theme in code: a Tailwind config, a `globals.css`, a theme file, a tokens
     export from a design tool;
   - the guideline of the component library the project uses (shadcn/ui, Material, Fluent,
     Carbon, Ant Design, plain Tailwind, any other);
   - nothing written at all: the person describes the feel in the chat. Then the conversation is
     the source, cited as such.
3. **The component library**, if any: its configuration (`components.json`, a theme provider, a
   package in the manifest) and its version. None is a valid answer; the page then draws in a
   neutral idiom.
4. **What exists.** Screens already built, earlier design files (`id="design-data"`), and other
   designs of a kit: the architecture's services, the database's tables, an agent graph, so
   screens can link to what they show.
5. **The fonts**: which families, where their files are, and their licences.

Then tell the person, in a few lines, what you read, what you take as given, and what the sources
do not say.

## 2. Take the principles from the sources

List the UX principles the sources state: each with an id, a one-sentence statement and its
source (document, section, its words). Never invent one. A rule the screens need and no source
states is a **proposal**: write it, mark it `proposed`, and add its question to "Open questions".
Show the person the list and let them correct it before drawing anything.

## 3. Settle the directions and screens with the person

Go one element at a time; propose from the sources, ask the few questions that decide it, record
the answer. Ask in small batches.

When nobody can answer (a worker with no way to ask, an unattended run), do not stop and do not
decide silently: take the option you would recommend, record each such choice as an open question
that names what was chosen and why, and set the page's status to Draft so a reader sees that no
person has agreed to it.

1. **The screens.** Which screens (four to six is enough to judge a look: a dashboard, a list, a
   detail with a form, a conversation, a phone screen), their device, and their states: the
   default, and the empty, loading and error states each one really has.
2. **The directions.** The first direction follows the sources as closely as they allow. Add one
   or two alternatives that differ on purpose (calmer or denser, another accent, another library's
   idiom), each with a one-line idea. A direction that departs from the sources is a proposal.
3. **The tokens** per direction, light and dark: the roles in [`schema.md`](schema.md), the fonts,
   the scale, radius, spacing, shadow and density. Take values from the sources first; where they
   give a brand colour but no scale, derive the rest and say so.
4. **Contrast.** Declare the pairs that carry text and controls. Fix a failing pair in the tokens,
   not in the screens.
5. **The component rules**: variants, wording, what each state looks like, from the sources.

Write a first file (step 5) once one direction and two screens exist, so the person sees it early,
and keep it current as you go.

## 4. What is recorded, not guessed

- **An open question** is anything the sources leave open or contradict, or that someone else must
  decide. Record it in the "Open questions" card: the question, who answers it, what it blocks, and
  how the page draws it until then. Everything marked `proposed` names its row.
- **A decision** the person makes goes in the "Decided" card, in one line.
- **A change to another document** (the guideline says one thing, the person decides another) goes
  in "Document updates needed". This skill never edits that document.

## 5. Write the file

1. **Where.** Ask the person where to write it. If the repository keeps planning or design
   documents in a folder, suggest it, as `<name>-ui-design.html`; otherwise ask. Never overwrite an
   existing file without the person's yes.
2. **Copy** [`template.html`](template.html) there. Then change only two places: the JSON block
   and the build section. Never edit the page's script or styles in a design file: a file that
   needs a different drawing, or a new idiom, is a change to `template.html`, made and reviewed on
   its own.
3. **The JSON block** ([`schema.md`](schema.md)): replace the whole placeholder design; leave none
   of it behind.
4. **Screens.** Write each state's markup with the page's primitive classes and the tokens
   (`var(--primary)`), never raw colours, so one markup draws every direction. Use real content in
   the product's own words, not lorem ipsum. Put `data-note="<n>"` on what each note points at.
   No scripts, event handlers or outside addresses (`schema.md`, "Writing screen markup").
5. **Fonts.** Embed a font only when its licence allows it and you have the file: as a `data:` URI
   in `data`, with `licence` and `source`. Otherwise declare it with its stack; the page says the
   specimen is in the fallback. Never point at a font server.
6. **Links.** Give a screen `links` to the names other designs own (a table, a service, an agent),
   exactly as those designs write them.
7. **The build section**: Decided, Open questions, Document updates needed. Delete a card that has
   nothing to say rather than leaving placeholder text.
8. **The comment at the top** of the file stays: it tells a reader of the source where the design
   lives. Change its first line to name this design.

## 6. Verify

Run each and fix what fails before showing the person:

1. `python3 -I <this skill's folder>/check_design.py <file>`: the JSON parses, every id resolves,
   every principle has a source or a question, every direction has every token, every contrast
   pair holds, and nothing loads from the network or runs. Read its warnings too.
2. **Render it.** In a browser, or headless: no script error in the console, no "design data has
   problems" banner. Open every view; switch every direction; switch a screen's states; look at
   Compare; press a copy button in the Hand-off. If the browser tool will not open a file from disk,
   serve the file's folder on `127.0.0.1` for the check and stop the server after. Look at it in both themes, with the page's Light
   and Dark switch. If you cannot render it, say so plainly; never say it works unseen.
3. **Look at the screens as a stranger would.** Text that overflows, a screen that only works in
   one direction, a state that looks like another, a note on nothing: fix the markup or the tokens.
4. **Leftovers.** Nothing of the template's example (Parcel desk, its screens and sources) is left
   in the JSON block or the build section: search the file for its words. The sample text in the
   Look and Components views belongs to the page and names no product.

## 7. Hand it over

Tell the person where the file is, how to open it (any browser, no network needed), which
direction you recommend and why, what is still open, and what the checks found. The person chooses
a direction; record it as `chosen`, and the hand-off is then for that one. Anything the
repository's own instructions ask after a design step (a log entry, a commit, a pull request)
follows those instructions, not this skill.

**Publishing it** (wherever the person's agent can publish a page) happens only when the person
says yes to it. The published page is a viewer: publish the repository file as it is, and after
any later change publish again from the repository file. Never edit the published copy, and never
treat it as the source.

## 8. Revise an existing design

1. Read the whole file, and run the checker on it.
2. Change only its JSON block and build section, as in step 5, and keep everything already decided
   unless the person changes it. An open question answered becomes a decision, with its answer, and
   the proposal that named it loses its mark.
3. Verify as in step 6, and tell the person what changed: screens, states, directions and tokens
   added, changed and removed, and questions opened or closed.

## Never

- Invent a UX principle, or present a proposal as decided: it is marked and it is an open question.
- Copy a colour off a screen into the hand-off, or write the hand-off by hand: it is generated from
  the same tokens the screens are drawn with.
- Write application code, theme files or other documents: the hand-off says what they should
  hold, and the team writes them.
- Keep the design anywhere but the one HTML file: no Markdown copy, no second JSON file, no
  generator. The checker is the only script, and it only reads. The page's "Save as Markdown" is a
  copy for the team, not a source.
- Edit the page's script or styles inside a design file, or make the page load anything from the
  network (fonts, scripts, images, stylesheets).
- Put a script, an event handler or a `javascript:` address in a screen.
- Embed a font whose licence does not allow it, or one without its licence and source named.
- Put a credential, a key, a token or a real person's data in a design file; example people are
  invented.
- Publish, commit or push without the person's yes.

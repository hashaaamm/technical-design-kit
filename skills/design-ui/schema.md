# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the six views (Overview, Look,
Components, Screens, Compare, Hand-off) and the hand-off text; nothing else in the file needs
changing. `check_design.py` checks everything below.

Text in any string is escaped when drawn, except markup; `` `backticks` `` become code. Never
write `</` in the JSON: write `<\/` instead (JSON allows it), or the browser ends the block early.
Write a design through [`pack.py`](pack.py) and its working folder (last section): there, markup
is plain HTML in its own files, and the escaping is done for you.

The words: a **source** is a document the design was read from. A **principle** is a UX rule a
source states. A **direction** is one complete look: tokens for light and dark, fonts, type scale,
radius, spacing, shadow, density. A **screen** is one page or panel of the product, drawn in one or
more **states**. A **proposal** is anything no source states: it is marked, and it names its row
in the "Open questions" card.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `docs` | `{ "<docId>": { "name", "path", "what" } }` | The sources read, in the Overview. `path` is where it is (a file, a folder, a URL to a document; empty for a conversation) |
| `library` | `{ "id", "name", "version", "source", "map" }` | The component library the screens are drawn in the idiom of, and where that was read. `id` is any library, or `"none"`. `map` (below) adds to or overrides the mapping from the page's classes to the library's components |
| `principles` | list of principles | The UX principles table; each screen and component cites them |
| `contrast` | list of `{ "fg", "bg", "use" }` | The colour pairs checked in every direction, on top of the nine that are always checked (below) |
| `directions` | list of directions | The direction switcher, Look, Components, Compare, Hand-off |
| `components` | list of components | The product's own components (rules and examples) above the primitives, and the hand-off's component rules |
| `rules` | `{ "do": [...], "dont": [...] }` | The hand-off's do and don't for the whole UI |
| `css` | string | Layout CSS shared by every screen (an app shell, a sidebar). Scoped: it never reaches the page |
| `screens` | list of screens | The Screens and Compare views |

The open questions are not in the JSON: they are the rows of the "Open questions" card in the
build section, which the hub also reads. The page copies them into the Overview and the hand-off,
and the checker reads their ids.

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"ui"` | Required, always this value: it tells a design kit what this file is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed, ... |
| `foot` | string | The footnote: what the design was built from |
| `chosen` | direction id or `null` | The direction the person chose: marked on every view, shown first, and the hand-off is for it. Until then each direction has a "Choose this direction" button that copies a one-line instruction for the person to paste to their agent. (An older file has it at the top level; the checker asks to move it) |

## Principles

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique: `P1`, `P2`, ... |
| `title` | string | A short name, shown on chips |
| `statement` | string | The principle, in one sentence |
| `source` | `{ "doc", "where", "says" }` | Required unless `proposed`: `doc` is a key of `docs`, `where` the section, `says` its words or a close paraphrase |
| `proposed`, `question` | `true`, an open question id | A principle no source states: the page marks it, and `question` names its row in "Open questions" |

## Contrast pairs

`fg` and `bg` are token names; `use` is `body` (text at body size: WCAG AA needs 4.5:1) or `ui`
(large text, icons, borders and focus rings: 3:1). The page computes every pair, light and dark,
with the WCAG 2 formula and shows pass or fail. The checker warns below the minimum, and errors
when a `body` pair is below 3:1.

**Which pairs.** Nine are checked in every design as `body`, declared or not, by the page and by
the checker: `foreground` on `background`, `muted-foreground` on `background`, and every role's
own foreground on it: `card-foreground` on `card`, `primary-foreground` on `primary`,
`secondary-foreground` on `secondary`, `accent-foreground` on `accent`, `destructive-foreground` on
`destructive`, `success-foreground` on `success`, `warning-foreground` on `warning`. So a status
foreground on its status colour is always checked: the hand-off gives the two to the library as a
pair. Nothing has to be declared for them; restate one in `contrast` only to change its `use`
(a `success-foreground` that is only ever an icon is `ui`).

`contrast` holds what is declared on top: every other combination the screens put text, an icon
or a border on. That is text on a surface other than its own (`muted-foreground` on `muted` or on
`card`), a colour used as text or as a line (`primary`, `destructive` or `ring` on `background`),
and every pair that involves one of the product's own tokens (below), which are checked only when
declared. A pair may name a product's own token when every direction gives it.

## Directions

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `name` | strings | Unique id; the name on the switcher |
| `idea` | string | One line: what this look is and why |
| `feel` | list of strings | Three or so words, as chips |
| `recommended` | `true` | Marks the one you recommend |
| `proposed`, `question` | `true`, `"light"` or `"dark"`; an open question id | `true`: a direction that departs from the sources (another library, a colour the brand does not name). `"dark"` or `"light"`: only that theme is a proposal, because the sources give the other and say nothing of this one; the page then shows the mark only where that theme is shown (the screens in that theme, its half of the Look view, its block of the hand-off). `question` names the row either way |
| `library` | string | Draw this direction in another library's idiom than `library.id`, to compare |
| `light`, `dark` | `{ "<token>": "#rrggbb" }` | Every token below, for each theme, and the product's own tokens after them |
| `fonts` | `{ "sans", "display", "mono" }` | Each a font (below); `sans` is required |
| `scale` | list of `{ "name", "size", "line", "weight" }` | The type scale. Names `display`, `h1`, `h2`, `h3`, `body`, `small`, `caption`; screens use them as `.t-<name>` |
| `radius` | CSS length | The base radius. Controls use it; cards use 1.5 times it |
| `space` | number | The spacing base in pixels (4 is common); paddings are multiples of it |
| `density` | `compact`, `comfortable` or `spacious` | Control height (30, 36, 42 px) and table row padding |
| `shadow` | `{ "sm", "md" }` | CSS box-shadows: cards and buttons, then toasts and dialogs |

The tokens, each required in `light` and `dark`: `background`, `foreground`, `card`,
`card-foreground`, `muted`, `muted-foreground`, `primary`, `primary-foreground`, `secondary`,
`secondary-foreground`, `accent`, `accent-foreground`, `destructive`, `destructive-foreground`,
`success`, `success-foreground`, `warning`, `warning-foreground`, `border`, `input`, `ring`.
They are the roles most component libraries theme by; the hand-off maps them onto the library's
own keys.

**The product's own tokens.** A colour the sources name that is none of these roles (a soft status
background, a `brand-soft`, a chart colour) goes in `light` and `dark` beside them, under the
product's own name. Never squeeze it into a fixed role it is not, and never write it as a raw
colour in a screen. The name is kebab-case (`success-soft`), not a fixed role and not a variable
the page sets itself (`radius`, `space`, `scrim`, `frame-h`, `control-h`, `row-pad`, `font-*`,
`shadow-*`, `fs-*`, `lh-*`, `fw-*`). A token given in one theme is given in the other, and a token
the markup or a contrast pair uses is given by every direction, since one markup draws them all
(an alternative direction derives its own value). The page emits each as a CSS variable like the
fixed ones (`var(--success-soft)`), shows them in the Look view under "Product's own", and writes
them into every hand-off export: the CSS variables, the theme file, `tokens.json` and each build
brief. They are checked for contrast only in the pairs `contrast` declares.

**The backdrop.** `--scrim` is the page's own variable for what dims the screen behind a dialog
or a sheet: black at 45% in light and 66% in dark, so it darkens in both. It is not a token of the
design and is not set in `light` or `dark`. Never build a backdrop from `--foreground` or another
token: tokens invert between themes, and the backdrop turns into a light wash in dark.

### Fonts

| Key | Shape | Meaning |
| --- | --- | --- |
| `family` | string | The family name |
| `stack` | string | Required: the CSS font stack, the family first and a generic family last. The page draws with it |
| `data` | `data:font/woff2;base64,...` | The font file itself, embedded, so the page shows the real face with no network: the form for a font with one file. In the working folder, `"file": "fonts/<name>.woff2"` in its place |
| `files` | list of `{ "weight", "style", "data", "source" }` | In place of `data`, one embedded file per weight and style, so a bold heading is the real bold. `weight` is a number (`400`, `600`, `700`), or the range of a variable font as `"100 900"`; `style` is `normal` (the default), `italic` or `oblique`; `data` is as above (`file` in the working folder); `source` is that file's own, when the font's `source` does not say it. The page writes one `@font-face` per file |
| `licence`, `source` | strings | Required with `data` or `files`: the licence that allows redistributing it (SIL Open Font License, Apache 2.0, ...), and where the files came from (`node_modules/@fontsource/inter/files/inter-latin-400-normal.woff2`, `public/fonts/...`). `source` is on the font, or on every one of its `files` |
| `fallback` | `{ "why", "question" }` | Only for a font that is not embedded: what was looked for and why no file can be embedded, and the open question that asks for it |

**Embed whenever you can.** A font is embedded when a file of it is available to the project (in
the repository, or in an installed dependency such as a font package's files) and its licence
allows redistribution. Look in those places before settling for a fallback. A fallback is the
exception: the page draws with the first font of the stack the reader's computer has, says so
beside every specimen and screen, and the font carries `fallback` with its open question. The
checker warns when the recommended (or chosen) direction shows a font that is neither embedded nor
so recorded; a family that is itself a system font (`system-ui`) needs neither. Never a URL to a
font.

**Every weight the look uses.** A font with one file is drawn in that weight only: the browser
fakes every other one, and a faked bold is not the heading the team will ship. Embed each weight
the type scale and the sources use (often 400, 500, 600, 700) as `files`, or a variable font once
with its range, when the files are available under the same rules. The checker warns when the
recommended (or chosen) direction embeds `sans` or `display` in a single weight; `mono` is left
alone. A font given as one `data` has no weight of its own: name the weight in `source`.

## Components

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `name` | strings | Unique id; the heading |
| `principles` | list of principle ids | What the rules serve |
| `rules` | list of strings | How the component is used here: variants, sizes, wording |
| `do`, `dont` | lists of strings | Short examples |
| `proposed`, `question` | `true`, an open question id | A rule no source states |
| `classes` | list of class names | The classes that mark this component in a screen's markup (`["badge"]`, `["timeline", "tl"]`). A screen's build brief carries the rules of the components whose classes it uses; a component with no `classes` goes in every brief |
| `examples` | list of `{ "id", "label", "html", "css" }` | The component drawn, in the current direction, under its rules: one example per state or variant that matters. `id` names its file in the working folder; `label` says what it shows; `html` and `css` are written like a screen's (below), and the shared `css` applies |

**The product's own components.** A part of the product that appears in more than one screen, or
that carries the product's character (a status badge with its words, a tracking timeline, a chat
message, a metric card), is a component here, with examples of its states. The checker warns when
no component has an example. The Components view draws them first; the library's primitives
(buttons, input, select, checkbox, radio, switch, tabs, badge, card, alert, dialog, toast, table,
avatar, skeleton, empty state) follow under "Primitives", drawn by the page from the tokens with no
data.

## Screens

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique, of letters, digits, `-`, `_`, `.`: it names a folder and a `data-go` target. The select id is `screen:<id>` |
| `name` | string | The screen's name as the code will write it (a route name, a component name). Owned by this design |
| `title`, `desc` | strings | The heading and one paragraph |
| `route` | string | Shown in the frame's address bar |
| `device` | `desktop`, `tablet` or `mobile` | The frame it opens in: 1280, 834 or 390 pixels wide, scaled to fit, or at 100% (the Zoom switch, and Open). Open shows one screen alone at real size or fitted to the window's width, with a switcher for the screen and the state (the left and right arrow keys step through every state of every screen), the direction and the theme |
| `principles` | list of principle ids | Required, at least one: what the screen shows |
| `notes` | list of `{ "n", "says", "principle" }` | Numbered notes, one list per screen, shared by all its states: a number means the same thing in every state. `data-note="<n>"` on an element of a state's markup draws the number on it (when the reader turns Notes on), and the list beside the screen shows only the notes of the state on show; give a part that only one state has a number of its own |
| `css` | string | CSS for this screen only |
| `links` | list of `{ "kind", "name", "note" }` | This screen in other designs of a kit (below) |
| `proposed`, `question` | `true`, an open question id | A screen no source asks for |
| `states` | list of states | Required: the default first, then empty, loading, error, as the screen has them |

A state is `{ "id", "label", "html", "css", "desc", "route", "height" }`. `html` is the screen's markup
in that state. `route` is the address this state shows when it differs from the screen's (a
register state on a sign-in screen).

`height` is optional, and best left out. With none, the frame is as tall as the state's content,
and never shorter than a viewport of its width: 720 px for `desktop`, 1112 for `tablet`, 844 for
`mobile`. Give `height` (200 to 4000) only when the sources fix the frame's height. The page sets
`--frame-h` to that height, or to the viewport's, for the screen's outer element to fill:
`min-height: var(--frame-h)`, never a number of its own.

A `height` smaller than the content cuts nothing off, and it is said: the frame grows, carries
"Content is N px taller than this frame" above it and `data-overflow="N"` on its `.frame`
element, and the banner at the top of the page lists every such state. `window.designOverflows()`
returns them all, for every direction, as `[{ screen, state, direction, height, over }]`: an
empty list is the pass. The checker does not render, so it checks only that `height` is a number
in range, never that the content fits.

### Writing screen markup

The page's own rules for headings and paragraphs (no margin) weigh nothing, so a screen's CSS wins
over them with a single class.

Markup is plain HTML with the page's primitive classes; the look comes from the tokens, so one
markup draws every direction. Each screen is drawn in its own shadow root: its CSS cannot leak into
the page, and the page's cannot leak into it.

- **Primitives:** `btn` with `btn-primary`, `btn-secondary`, `btn-outline`, `btn-ghost`,
  `btn-destructive`, `btn-link`, `btn-sm`, `btn-lg`, `btn-icon`; `field`, `label`, `input`
  (`is-invalid`), `textarea`, `input-icon`, `field-hint`, `field-error`, `select`; `checkbox`,
  `radio` (`is-checked`), `switch` (`is-on`); `tabs`, `tab` (`is-active`); `card`, `card-header`,
  `card-title`, `card-desc`, `card-content` (`flush`), `card-footer`; `badge` with `badge-secondary`,
  `badge-outline`, `badge-success`, `badge-warning`, `badge-destructive`; `alert`
  (`alert-destructive`), `alert-title`; `backdrop` (`backdrop-over` to lay it over the whole screen), `dialog`, `dialog-actions`; `table`
  (`is-selected` on a row); `toast`; `avatar`; `skeleton`; `separator`; `kbd`; `empty`,
  `empty-icon`; `navitem` (`is-active`).
- **Type and layout helpers:** `t-display`, `t-h1`, `t-h2`, `t-h3`, `t-body`, `t-small`,
  `t-caption`, `muted`, `strong`, `mono`, `num` (tabular figures); `row`, `col`, `wrap`,
  `between`, `grow`, `full`, `gap-1` to `gap-6`, `grid-2`, `grid-3`, `grid-4`.
- **Icons:** inline `<svg class="i">`, drawn with `currentColor`. Leave out `xmlns`: inline SVG
  needs none, and its address would read as a remote URL.
- **Click-through:** `data-go="<state id>"` (a state of the same screen) or
  `data-go="<screen id>:<state id>"` on an element makes a click on it switch to that state, in
  Screens, Open and Compare. No script: the page handles it. Put it on the main path of every
  screen (the primary action, the navigation, a row that opens its detail, "Try again"); the
  checker errors on a target that does not exist and warns on a screen with several states and
  nothing to click.
- **CSS variables** for anything custom: `var(--primary)`, `var(--radius)`, `var(--space)`,
  `var(--font-mono)`, `var(--fs-h2)`, `var(--shadow-md)`, a product's own token
  (`var(--success-soft)`), and so on. Never a raw colour. The checker errors on a product's own
  token that some direction does not give, and warns on a `var(--name)` nothing defines.
- **A dialog or a sheet over the screen:** the state's markup ends with
  `<div class="backdrop backdrop-over"><div class="dialog">...</div></div>`. A backdrop of your
  own is `background: var(--scrim)`.
- **Never:** a `<script>`, an `on...=` attribute, a `javascript:` address, an `<iframe>`, `<form>`
  or `<link>`, an `@import`, or any address outside the page in `src`, `href` or `url()`. The
  checker refuses them, and the page strips them before drawing.

## The mapping

The Hand-off and every build brief carry a table from the page's primitive classes to the library's
components. The page ships one for the `shadcn` idiom (`btn-outline` is `<Button variant="outline">`)
and one for the `material` idiom (`input` is `<TextField variant="filled">`); the `neutral` idiom maps
onto plain HTML elements to translate. `library.map` adds to it or overrides it, including the
project's own classes: `{ "timeline": "<TrackingTimeline> (components/tracking-timeline.tsx)" }`.
It applies to the directions drawn in the design's own library.

## Idioms

The page draws the same markup in the idiom of the design's library: the shape of its buttons,
fields, cards and tabs.

| Idiom | Chosen when `library.id` (or a direction's `library`) contains | Looks like |
| --- | --- | --- |
| `shadcn` | `shadcn`, `radix` | Bordered cards, outlined fields, pill-group tabs; hand-off as a `globals.css` for Tailwind CSS 4 |
| `material` | `material`, `mui`, `m3`, `vuetify` | Pill buttons, filled fields, elevated cards, underlined tabs; hand-off as a Material UI theme |
| `neutral` | anything else, or `none` | Plain borders, no shadows; hand-off as CSS variables and a Tailwind `@theme` to map onto the library's own keys |

A library with no idiom is still drawn, in its tokens, and its hand-off says to map them. Adding
an idiom is a change to `template.html`, made and reviewed on its own.

## In a design kit

A technical design kit (the `technical-design-kit` skill) shows several design files on one screen and links what they
share by name. This page works the same opened alone.

- **Kind:** `meta.kind` is `"ui"`.
- **Names it owns:** every screen's `name` (`screens[].name`), as a `screen`, selected by
  `screen:<screens[].id>`. Other designs refer to a screen by that exact name.
- **What can be selected:** a screen, by `screen:<id>`; a principle, by `principle:<id>`; a
  direction, by `direction:<id>`; a component rule, by `component:<id>`.
- **Links out:** `links` on a screen names what it shows from another design:
  `{ "kind": "<that design's kind>", "name": "<the name as that design writes it>", "note" }`,
  for example the table a list reads, the service that serves the page, the agent behind a chat.
  The Screens view lists them under "In other designs"; inside a kit each is a button that opens
  that design at that thing. The kit's builder reports a link that lands on nothing.
- **Numbers:** `screens`, their `states`, `directions` and `principles`.
- **The address:** `#select=<select id>` opens the page with that thing shown.
- **Messages:** the page tells the hub when it is ready and which screen the reader opened, and
  takes the theme and a selection from it. Outside a frame it sends nothing.

## The working folder (`pack.py`)

The design file is the single source of truth; the folder is working material, so that markup is
written as markup. `pack.py unpack` makes the folder from a design file at any time, and
`pack.py build` makes the design file from the folder and this skill's `template.html` (so a build
also brings the page up to date). `build` then `unpack` then `build` gives the same file.

| Path | Holds |
| --- | --- |
| `design.json` | Everything above except markup, CSS and font bytes, as plain JSON (no `<\/` needed) |
| `build.html` | The inside of the build section: its heading and the Decided, Open questions and Document updates cards |
| `shared.css` | The top-level `css` |
| `screens/<screen id>/<state id>.html` | A state's `html`: required for every state |
| `screens/<screen id>/<state id>.css` | A state's `css`, when it has one |
| `screens/<screen id>/screen.css` | A screen's `css`, when it has one |
| `components/<component id>/<example id>.html` | An example's `html`: required for every example |
| `components/<component id>/<example id>.css` | An example's `css`, when it has one |
| `fonts/<file>.woff2` | A font file (`.woff2`, `.woff`, `.ttf`, `.otf`); its font, or the entry of its `files`, says `"file": "fonts/<file>.woff2"` where the design file says `data`. `unpack` names them `fonts/<direction id>-<role>.woff2` for a single `data` and `fonts/<direction id>-<role>-<weight>.woff2` for each of `files` (`-italic` added, `100-900` for a range); any name in `fonts/` builds |

`build` refuses a folder with a missing markup file, a value given both in `design.json` and in a
file, a font file that is not in `fonts/`, or a `design.json` that does not parse, and names what
is wrong; it lists files nothing names. It then runs the checker on the result. In `design.json`,
a state is `{ "id", "label", "desc", "route", "height" }` and its markup is its file; `build` puts
`html` and `css` last in each object.

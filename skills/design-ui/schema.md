# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the six views (Overview, Look,
Components, Screens, Compare, Hand-off) and the hand-off text; nothing else in the file needs
changing. `check_design.py` checks everything below.

Text in any string is escaped when drawn, except screen markup; `` `backticks` `` become code.
Never write `</` in the JSON: write `<\/` instead (JSON allows it), or the browser ends the block
early. Screen markup is full of closing tags, so this applies to every one of them.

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
| `library` | `{ "id", "name", "version", "source" }` | The component library the screens are drawn in the idiom of, and where that was read. `id` is any library, or `"none"` |
| `chosen` | direction id or `null` | The direction the person chose. Until then the hand-off is for the direction on show, and says so |
| `principles` | list of principles | The UX principles table; each screen and component cites them |
| `contrast` | list of `{ "fg", "bg", "use" }` | The colour pairs checked in every direction. Default: five body-text pairs (below) |
| `directions` | list of directions | The direction switcher, Look, Components, Compare, Hand-off |
| `components` | list of components | The rules under the gallery, and the hand-off's component rules |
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
when a `body` pair is below 3:1. With no `contrast`, the pairs are `foreground` on `background`,
`card-foreground` on `card`, `muted-foreground` on `background`, `primary-foreground` on `primary`
and `destructive-foreground` on `destructive`.

## Directions

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `name` | strings | Unique id; the name on the switcher |
| `idea` | string | One line: what this look is and why |
| `feel` | list of strings | Three or so words, as chips |
| `recommended` | `true` | Marks the one you recommend |
| `proposed`, `question` | `true`, an open question id | A direction that departs from the sources (another library, a colour the brand does not name) |
| `library` | string | Draw this direction in another library's idiom than `library.id`, to compare |
| `light`, `dark` | `{ "<token>": "#rrggbb" }` | Every token below, for each theme |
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

### Fonts

| Key | Shape | Meaning |
| --- | --- | --- |
| `family` | string | The family name |
| `stack` | string | Required: the CSS font stack, the family first and a generic family last. The page draws with it |
| `data` | `data:font/woff2;base64,...` | The font file itself, embedded, so the page shows the real face with no network |
| `licence`, `source` | strings | Required with `data`: the licence that allows embedding it, and where the file came from |

A font without `data` is declared: the page draws with the first font of the stack that the
reader's computer has, and says so beside every specimen and screen. Never a URL to a font.

## Components

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `name` | strings | Unique id; the heading |
| `principles` | list of principle ids | What the rules serve |
| `rules` | list of strings | How the component is used here: variants, sizes, wording |
| `do`, `dont` | lists of strings | Short examples |
| `proposed`, `question` | `true`, an open question id | A rule no source states |

The gallery itself (buttons, input, select, checkbox, radio, switch, tabs, badge, card, alert,
dialog, toast, table, avatar, skeleton, empty state) is drawn by the page from the tokens; it needs
no data.

## Screens

| Key | Shape | Meaning |
| --- | --- | --- |
| `id` | string | Unique; the select id is `screen:<id>` |
| `name` | string | The screen's name as the code will write it (a route name, a component name). Owned by this design |
| `title`, `desc` | strings | The heading and one paragraph |
| `route` | string | Shown in the frame's address bar |
| `device` | `desktop`, `tablet` or `mobile` | The frame it opens in: 1280, 834 or 390 pixels wide, scaled to fit |
| `principles` | list of principle ids | Required, at least one: what the screen shows |
| `notes` | list of `{ "n", "says", "principle" }` | Numbered notes, one list per screen, shared by all its states: a number means the same thing in every state. `data-note="<n>"` on an element of a state's markup draws the number on it; give a part that only one state has a number of its own |
| `css` | string | CSS for this screen only |
| `links` | list of `{ "kind", "name", "note" }` | This screen in other designs of a kit (below) |
| `proposed`, `question` | `true`, an open question id | A screen no source asks for |
| `states` | list of states | Required: the default first, then empty, loading, error, as the screen has them |

A state is `{ "id", "label", "html", "css", "desc", "route", "height" }`. `html` is the screen's markup
in that state. `route` is the address this state shows when it differs from the screen's (a
register state on a sign-in screen). `height` is the least height of its frame in pixels, for a
state taller than the screen's others (a long summary, an open dialog).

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
  (`alert-destructive`), `alert-title`; `backdrop`, `dialog`, `dialog-actions`; `table`
  (`is-selected` on a row); `toast`; `avatar`; `skeleton`; `separator`; `kbd`; `empty`,
  `empty-icon`; `navitem` (`is-active`).
- **Type and layout helpers:** `t-display`, `t-h1`, `t-h2`, `t-h3`, `t-body`, `t-small`,
  `t-caption`, `muted`, `strong`, `mono`, `num` (tabular figures); `row`, `col`, `wrap`,
  `between`, `grow`, `full`, `gap-1` to `gap-6`, `grid-2`, `grid-3`, `grid-4`.
- **Icons:** inline `<svg class="i">`, drawn with `currentColor`. Leave out `xmlns`: inline SVG
  needs none, and its address would read as a remote URL.
- **CSS variables** for anything custom: `var(--primary)`, `var(--radius)`, `var(--space)`,
  `var(--font-mono)`, `var(--fs-h2)`, `var(--shadow-md)`, and so on. Never a raw colour.
- **Never:** a `<script>`, an `on...=` attribute, a `javascript:` address, an `<iframe>`, `<form>`
  or `<link>`, an `@import`, or any address outside the page in `src`, `href` or `url()`. The
  checker refuses them, and the page strips them before drawing.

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

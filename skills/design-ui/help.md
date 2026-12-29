# Help: design-ui

**What it does.** Shows how a product's screens will look before they are built. It reads the UX decisions you have
and writes one page: the palette with its contrast checked, the type, the components, every screen in its states, two
or three directions side by side, and the build hand-off generated from what is shown.

**Use it when** you have a UX guideline, design tokens, a theme or a described feel, and want to see real screens,
compare looks, or hand a team the exact look to build. It shows; it does not plan the UX.

## How to call it

It takes the mode from your words and from `revise:`.

| You type | What happens |
| --- | --- |
| `/design-ui` | Finds the UX sources, the component library and the fonts, says what it found and what they do not say |
| `/design-ui the operator screens` | The same, for the product or screens you name |
| `/design-ui draw the UI as it is built` | Reflect: the theme and components in the code are the source |
| `... revise: docs/designs/app-ui-design.html` | Revise: changes that design file |
| `... ux: DESIGN.md EXPERIENCE.md` | Reads the UX sources you name, and does not search for them |
| `... library: shadcn/ui` | Draws in the idiom of that component library |
| `... screens: dashboard, order list, order detail` | Draws the screens you list |
| `... out: docs/designs/app-ui-design.html` | Where the file goes. Without it, it asks |

## Which mode to choose

| You have | Mode | What it does |
| --- | --- | --- |
| UX decisions in documents, code or the conversation | Show | Draws the screens from them, and offers two or three directions |
| A UI that is written down and also built | Show | The documents say what is meant; the code gives the real copy, names and tokens |
| A design file, and a change, or a direction you chose | Revise | Changes only what the change touches |
| A UI that is built, and no document of its look | Reflect | Draws the screens as they are |

## Which skill instead

| The question is | Use |
| --- | --- |
| The steps a user or a process goes through, not the look | `design-flowchart` |
| What happens behind a screen when a button is pressed | `design-request-flow` |
| The services behind the screens | `design-architecture` |
| Several designs and one hub over them | `technical-design-kit` |

## What you get

One HTML file, at `out:` or where you say; it suggests `<name>-ui-design.html`. It opens in any browser, with nothing
loaded from the network. Its Hand-off view gives the developers the CSS variables, the library's theme file, the
tokens, and a build brief per screen. A proposal the sources do not cover is marked, and listed as an open question.
When you ask, or when an architect writes next: `<name>-screens-brief.md` beside it, as Markdown for an agent to read.

## What it never does

It invents no UX principle, and does not present a proposal as decided. It writes no application code and no theme
file. It embeds no font whose licence does not allow it, and downloads no font without your yes. It never overwrites
a file, publishes, commits or pushes without your yes.

## Needs

Python 3, with no packages, for the checker and for writing the file. A browser, to look at the page. A UX source: a
document, tokens or a theme in code, or your description in the chat. A component library is optional.
`technical-design-kit.yaml` is optional: it sets whether a fresh worker makes the design (the default), and on which
model and effort.

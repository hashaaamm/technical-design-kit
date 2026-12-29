---
name: bmod-design
description: "The BMad module record for the technical design kit. Use only when a person asks to install or set up the design kit in a BMAD project; to make a design, use technical-design-kit or one of the design-* skills instead."
---

# The design kit's BMad module record

**`help`** (also `--help` or `-h`): show the person [`help.md`](help.md) as it stands, with its headings and tables, in
their language. Run no command, read nothing else and write nothing. Then stop.

This folder is how BMAD installs the technical design kit as a module with the code `design`.
It holds no instructions of its own.

To set the kit up in a BMAD project, ask `bmad` to run `bmad setup design`. Setup asks where
design pages go and how each design is made, and keeps the answers in `_bmad/config.toml`.

To make a design, use `technical-design-kit` for a set of designs and their hub, or one of the
`design-*` skills for a single design.

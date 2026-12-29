# Help: bmod-design

**What it does.** Nothing by itself. This folder is the record BMAD reads to install the Technical Design Kit as a
module with the code `design`.

**Use it when** you set the kit up in a BMAD project. Without BMAD, leave it unused.

## How to call it

| You type | What happens |
| --- | --- |
| `/bmod-design` | It says what this folder is, and which skill makes a design |
| Ask `bmad` to run `bmad setup design` | BMAD sets the kit up: it asks where design pages go and how each design is made |

## Which skill to choose

| You want | Use |
| --- | --- |
| A set of designs and one hub over them | `technical-design-kit` |
| One design | One of the `design-*` skills. `/technical-design-kit help` lists which one for which case |
| BMAD's agents to follow the design-first order | `/technical-design-kit connect to BMAD`, after setup |

## What you get

From `bmad setup design`: the answers to four questions (the folder for design pages, how each design is made, the
model and the effort), kept in `_bmad/config.toml`.

## What it never does

It makes no design and holds no instructions of its own.

## Needs

A BMAD project.

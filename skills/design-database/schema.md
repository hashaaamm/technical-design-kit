# The design-data schema

A design file is `template.html` with its JSON block and build sections filled. The JSON block is
the one line `<script type="application/json" id="design-data">` up to the next line `</script>`.
The page's script reads it and draws the header, the numbers, the diagram, the switchers, the
detail panel and the "at a glance" table; nothing else in the file needs changing.
`check_design.py` checks everything below.

Text in any string is escaped when drawn; `` `backticks` `` become code. Never write `</` in the
JSON: write `<\/` instead (JSON allows it), or the browser ends the block early.

The words are the same for every kind of store. An **entity** is a table, a collection, a view, or
something outside the database that a row points at. A **field** is a column, a document's key
(nested ones as a path, `address.city`) or an attribute. A **relation** is any reference from one
entity to another, enforced by the database or not.

## Top level

| Key | Shape | What the page draws from it |
| --- | --- | --- |
| `meta` | object | The header and footer (below) |
| `store` | object | The engine: the overview's first block (below). Required |
| `docs` | `{ "<docId>": "Document name" }` | The names sources cite. Each doc gets its own colour bar in the order listed |
| `diagram` | object | How the diagram is drawn (below). Optional |
| `about` | list of `{ "title", "text" }` or `{ "title", "items": [...] }` | Extra blocks in the overview: conventions every entity shares, naming, what is not stored |
| `groups` | list of `{ "id", "label", "desc" }` | The domains. Each gets a colour, a button in the switcher and a view of its own. At most six read well |
| `entities` | `{ "<entityId>": entity }` | Every box, and its detail panel |
| `relations` | list of relations | Every line |
| `access` | list of queries | The queries the design serves, listed in the overview; selecting one lights its entities |
| `flows` | list of flows | What one request reads and writes, in order; selecting one lights its path |

## `meta`

| Key | Shape | Drawn as |
| --- | --- | --- |
| `kind` | `"database"` | Required, always this value: it tells a design kit what this file is |
| `eyebrow` | string | The small line above the title |
| `title` | string | The page title (and the browser tab's) |
| `lede` | string | The paragraph under the title |
| `status` | `{ "label", "text" }` | A chip and a line beside the title: Draft, Agreed design, As built, ... |
| `foot` | string | The footnote at the bottom: what the design was built from |

## `store`

| Key | Shape | Meaning |
| --- | --- | --- |
| `engine` | string | Required: the database and its version, as decided or as found: "PostgreSQL 16", "DynamoDB", "MongoDB 7" |
| `kind` | string | In words: relational, document, key-value, wide-column, graph, ... |
| `facts` | `{ "Label": "value" }` | What holds for the whole store: how ids are made, time zones, schemas or namespaces, how it is migrated |
| `note` | string | A line under them |

## `diagram`

| Key | Shape | Meaning |
| --- | --- | --- |
| `title`, `sub` | strings | The canvas heading and its one line, for the view of everything |
| `direction` | `"TB"` (default) or `"LR"` | What is referred to sits above, or to the left of, what refers to it |
| `columns` | `"all"`, `"keys"` or `"none"` | Which fields the boxes show at first. Default: `all`, or `keys` past 14 entities |
| `perRow` | number | The most boxes in one row before it is cut in two. Default 5 |
| `layout` | `"auto"` (default) or `"manual"` | `manual` uses every entity's `x`, `y` |

## Entities

| Key | Shape | Meaning |
| --- | --- | --- |
| `name` | string | Required, unique: the name in the database, as code will write it |
| `kind` | `table` (default), `collection`, `view`, `external` | `external` is not in this database: an object store, a queue, another service's records. It has no fields to check |
| `group` | group id | Its domain: the box's colour |
| `status` | `new`, `changed`, `removed` | For a revision of an existing schema; absent means as it is |
| `oneLine` | string | What one row is, in one line. Also the "at a glance" table |
| `desc` | string | The paragraph under it |
| `owner` | string | The one part of the system that writes it |
| `writers`, `readers` | lists of strings | Who else writes it, and who reads it |
| `volume` | string | How many rows, how fast it grows, when that matters |
| `fields` | list of fields | Below |
| `indexes` | list of `{ "name", "fields": [...], "unique", "where", "why" }` | `why` names the query that needs it |
| `constraints` | list of strings, or of `{ "name", "rule", "why" }` | Checks and rules the database enforces, beyond keys and references |
| `lifecycle` | `{ "created", "changed", "deleted", "retention", "personal" }` | Each a sentence: when a row appears, changes and goes; how long it is kept; what personal data it holds |
| `refs` | list of strings | Requirement ids, as small chips |
| `sources` | list of `{ "doc", "where", "says" }` | "Why it exists and where it comes from"; `doc` is a key of `docs` |
| `links` | list of `{ "kind", "name", "note" }` | This entity in other designs of a kit (below). Relations take `links` too |
| `note` | string | A small note at the end; an assumption says here that it is one |
| `alone` | string | Why no relation names it, when that is on purpose |
| `rank`, `order` | numbers | Auto layout hints: the row (or column) at least, and the place in it |
| `x`, `y`, `w` | numbers | Manual layout: the box's centre; `w` fixes its width in either layout |

### Fields

| Key | Shape | Meaning |
| --- | --- | --- |
| `name` | string | Required, unique in its entity |
| `type` | string | Required: the type as the engine names it |
| `pk` | `true` | Part of the key. For a key-value store, the partition key and the sort key are both `pk`; say which in `note` |
| `nullable` | `true` | May be empty. Absent means it may not |
| `unique` | `true` | Unique by itself |
| `default` | string | The default the database gives |
| `enum` | list of strings | The values it may hold |
| `pii` | `true` | Personal data: marked with a dot in the diagram |
| `status` | `new`, `changed`, `removed` | For a revision |
| `note` | string | What it holds, when the name does not say |

A field is drawn as a reference (`FK`) when a relation lists it in `fields`.

## Relations

| Key | Shape | Meaning |
| --- | --- | --- |
| `from` | entity id | The entity that holds the reference |
| `fields` | list of field names | The fields of `from` that hold it. Empty only for `embed`, or when `from` is `external` |
| `to` | entity id | The entity referred to |
| `toFields` | list of field names | The fields of `to` referred to. Default: its key |
| `card` | `N:1` (default), `1:1`, `N:M` | Many `from` for one `to`; one for one; many for many (with no join entity, as in a document store) |
| `kind` | absent, `logical`, `embed` | Absent: the database enforces it. `logical`: a reference the database does not check (dashed). `embed`: stored inside the other (dotted) |
| `onDelete` | string | What happens to `from` when `to` is deleted, as the engine says it: CASCADE, SET NULL, RESTRICT |
| `label` | string | Words on the line. Without it, the line shows its field names when the boxes do not |
| `note` | string | Why, and what the reader should know: also where to say why no index covers it |
| `id` | string | Optional, unique |
| `sources` | list | As for entities |
| `via`, `fromSide`, `toSide`, `labelAt` | | Fix one line's path by hand: `via` the exact corners as `[x, y]`, leaving by side `l` or `r` (default `r`) and arriving by `l` or `r` (default `l`); `labelAt` places its label |

A line runs from the field that holds the reference to the field it refers to, out of the sides
of the two boxes; when a field is not drawn (keys only, a folded box), it runs from the box's
name and carries the field's name as a label. The line ends show the cardinality: a fork for many,
a bar for one, a ring when the reference may be empty (one of its `fields` is `nullable`). A
relation from an entity to itself is drawn as a loop.

## `access`

The queries that decide the keys and indexes. For a key-value or document store, write these
before the entities: the design follows them.

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the query in words: "A person's orders, newest first" |
| `entities` | list of entity ids | What it touches |
| `op` | `read` or `write` | |
| `by` | string | Which part of the system asks |
| `uses` | string | The key or index that serves it, by name |
| `how` | string | The shape of the query, in a sentence |
| `freq` | string | How often, when that matters |
| `sources` | list | As for entities |
| `note` | string | |

## Flows

| Key | Shape | Meaning |
| --- | --- | --- |
| `id`, `title` | strings | Unique id; the name shown in the overview |
| `example` | string | The request that starts it |
| `steps` | list of `{ "entity", "op", "says" }` | In order; `entity` is an entity id and may repeat; `op` is `read`, `insert`, `update` or `delete` |
| `note` | string | A closing note: one transaction or several, what it shows |

Selecting a flow lights its entities and the relations between consecutive steps, and lists the
steps.

## What the page draws by itself

- **The numbers** at the top: tables, collections, views, relations, fields, indexes, checks,
  groups, fields with personal data, stores outside the database.
- **One view per group**: its entities in full, and what they refer to or are referred to by in
  other groups as small dashed boxes.
- **The "at a glance" table**: every entity with its group, one line, owner and counts.
- **Room for the reader**: every box folds to its name (its arrow, or a double-click) and all of
  them at once; the fields shown switch between all, keys only and names only; the legend, the
  detail panel, each section of the panel and each card open and close; "Full screen" gives the
  whole window to the diagram and the panel; the search box lights the entities and fields whose
  name holds the text (`/` goes to it); Auto, Light and Dark set the colours (Auto follows the
  reader's system). None of this is in the JSON: it is the reader's, and a
  reload resets it. Only `diagram.columns` sets where the page starts.

## In a design kit

A technical design kit (the `technical-design-kit` skill) shows several design files on one screen and links what they
share by name. This page works the same opened alone.

- **Kind:** `meta.kind` is `"database"`.
- **Names it owns:** every entity's `name` (`entities.<id>.name`), as a `table`, `collection`,
  `view`, or a store outside the database. Other designs refer to a table by that exact name.
- **What can be selected:** an entity, by its id (the key in `entities`); a relation, by
  `rel:<id>`, where the id is the relation's `id` or `r<n>` for the n-th relation, counted from 1.
- **Links out:** `links` on an entity or a relation names the same thing in another design:
  `{ "kind": "<that design's kind>", "name": "<the name as that design writes it>", "note" }`.
  The panel lists them under "In other designs"; inside a kit each is a button that opens that
  design at that thing. The kit's builder reports a link that lands on nothing.
- **Numbers:** tables are `entities` whose `kind` is not `external`; relations are `relations`;
  fields and indexes are counted over the tables.
- **The address:** `#select=<select id>` opens the page with that thing selected.
- **Messages:** the page tells the hub when it is ready and what the reader selected, and takes
  the theme and a selection from it. Outside a frame it sends nothing.

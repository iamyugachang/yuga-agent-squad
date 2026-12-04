# Trino knowledge pack

Consult this when a ticket's 知識包 line names Trino and you face a design or planning question about what the project's version of Trino can and cannot do. It is a reference, not a required step: for behaviour you can run and observe at that version, running it is enough.

It holds two things: how to find the official Trino docs for the project's version, and a checklist of behaviour that differs between versions (`checklist.md`, attached to this skill).

The version the project runs and where its docs are stored are not written here. Both come from the Trino row of the component table in the repository's `AGENTS.md`. That row's docs path is called the **docs root** below, and every path in this pack is relative to it.

## Finding the docs

1. Read the Trino row of the component table: version, docs root, conventions file. Read the conventions file when the row names one.
2. Start at the `index` page in the docs root. Its `toctree` lists every section, and each section is an index page next to a directory of the same name: `sql`, `functions`, `connector`, `admin`, `language`, `security`. Pages are Markdown or reStructuredText depending on the version, so paths here are written without the extension. Follow the toctree to the page instead of guessing a file name, because the layout changes between versions.
3. Search, then read: `grep -rn "<term>" <docs root>` finds the page; open it and read the passage with line numbers. A citation is `<file relative to the docs root>:<line>`.
4. Confirm that what you are about to use exists in the project's version. What you remember may have been added later.
   - A statement or clause: one page per statement under `sql/`. The `Synopsis` block at the top of the page is the syntax this version accepts.
   - A function or operator: pages by topic under `functions/`, and `functions/list` is the alphabetical index of all of them.
   - A data type or reserved word: `language/`.
   - A configuration property: the `admin/properties` pages for the engine, the connector's page for a catalog.

   No passage in the docs root and none in the source (step 7) means this version does not have it. Say so, name the page where it would be, and use what that page does offer.
5. How Trino reads and writes another system is documented in Trino's own docs, one page per connector under `connector/`. This holds when the other system is a component with its own row in the table: Iceberg with Trino (catalog properties, table properties, type mapping, procedures, metadata tables) is `connector/iceberg` in the Trino docs root, not the Iceberg project's docs. The same goes for Hive, Delta Lake, Kafka and the database connectors. Settings shared by several connectors, such as the metastore, object storage and file formats, have pages of their own that the connector page links to; follow the link. Each connector page has a `SQL support` section: a statement the engine has is usable only where the connector lists it.
6. Release notes are one file per release under `release/`, named after the release, and the `release` page lists them in order. Each file has a `General` section and then one section per connector. Search all of them at once: `grep -rnF "<phrase>" <docs root>/release`. Newer versions mark breaking changes with `{{breaking}}`. The checkout holds the notes up to the project's version and nothing about later releases.
7. The docs root sits inside a checkout of the whole upstream repository at the project's version, so the source code is next to it. Read it when the docs are silent.
   - Whether a statement or clause parses: the grammar is one file, `find <checkout> -name SqlBase.g4`. A clause missing from the grammar does not exist. A clause the grammar has may still be rejected when it runs, so the statement's docs page decides whether it is supported.
   - A configuration property and its default: `grep -rn '@Config("<property>")' <checkout>`.
   - A function's signature: `grep -rnE 'Function\(.*"<name>"' <checkout>`.
   - What an error means: search the source for the message text.

## Using the checklist

`checklist.md` lists behaviour that changed between Trino versions. These are the places where SQL or configuration written from memory most often matches the wrong version. When a design or a change touches Trino, pick the items it touches. For each one:

1. Search the project's release notes for the phrase the item cites (`grep -rnF "<phrase>" <docs root>/release`).
2. The phrase is there: the change applies to the project's version. Read the entry and follow it.
3. The phrase is not there: the change came after the project's version, so the earlier behaviour applies. Look it up under the docs root.

The checklist says where to look; it is not evidence. The evidence is the passage in the project's own version of the docs.

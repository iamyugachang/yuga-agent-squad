# Airflow knowledge pack

Consult this when a ticket's 知識包 line names Airflow and you face a design or planning question about what the project's version of Airflow can and cannot do. It is a reference, not a required step: for behaviour you can run and observe at that version, running it is enough.

It holds two things: how to find the official Airflow docs for the project's version, and a checklist of behaviour that differs between versions (`checklist.md`, attached to this skill).

The version the project runs and where its docs are stored are not written here. Both come from the Airflow row of the component table in the repository's `AGENTS.md`. That row's docs path is called the **docs root** below, and every path in this pack is relative to it.

## Finding the docs

1. Read the Airflow row of the component table: version, docs root, conventions file. Read the conventions file when the row names one.
2. Start at `index.rst` in the docs root. Its `toctree` lists every section. Follow it to the page instead of guessing a file name, because the layout changes between versions.
3. Search, then read: `grep -rn "<term>" <docs root>` finds the page; open it and read the passage with line numbers. A citation is `<file relative to the docs root>:<line>`.
4. Release notes are `release_notes.rst` in the docs root. When that file is a single `include` line, the text is in the file it includes, elsewhere in the same checkout: follow the include; a citation names that file. Each release has its own section, and breaking changes sit under `Significant Changes`.
5. The docs root sits inside a checkout of the whole upstream repository at the project's version, so the source code is next to it. The Python API reference is generated from the source and is not in the docs root. For a class's import path, arguments or defaults, read the source (`grep -rn "class <Name>" <checkout>`). Configuration options and their defaults are defined in a `config.yml` in the source tree.
6. Operators, hooks and sensors for other systems ship in provider packages. Each provider has its own docs root and its own changelog, separate from the core docs root, and which classes are core and which belong to a provider changes between versions. Look a provider's behaviour up in that provider's docs, when the component table has a row for it.

## Using the checklist

`checklist.md` lists behaviour that changed between Airflow versions. These are the places where code written from memory most often matches the wrong version. When a design or a change touches Airflow, pick the items it touches. For each one:

1. Search the project's release notes for the heading the item cites (`grep -nF "<heading>"`).
2. The heading is there: the change applies to the project's version. Read the passage and follow it.
3. The heading is not there: the change came after the project's version, so the earlier behaviour applies. Look it up under the docs root.

The checklist says where to look; it is not evidence. The evidence is the passage in the project's own version of the docs.

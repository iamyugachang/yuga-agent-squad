# Airflow knowledge pack

Load this when a ticket's 知識包 line names Airflow. It holds two things: how to find the official Airflow docs for the project's version, and a checklist of behaviour that differs between versions (`checklist.md`, attached to this skill).

The version the project runs and where its docs are stored are not written here. Both come from the Airflow row of the component table in the repository's `AGENTS.md`. That row's docs path is called the **docs root** below, and every path in this pack is relative to it.

## Finding the docs

1. Read the Airflow row of the component table: version, docs root, conventions file. Read the conventions file when the row names one.
2. Start at `index.rst` in the docs root. Its `toctree` lists every section. Follow it to the page instead of guessing a file name, because the layout changes between versions.
3. Search, then read: `grep -rn "<term>" <docs root>` finds the page; open it and read the passage with line numbers. Cite it as `<file relative to the docs root>:<line>`.
4. Release notes are `release_notes.rst` in the docs root. When that file is a single `include` line, the text is in the file it includes, elsewhere in the same checkout: follow the include and cite that file. Each release has its own section, and breaking changes sit under `Significant Changes`.
5. The docs root sits inside a checkout of the whole upstream repository at the project's version, so the source code is next to it. The Python API reference is generated from the source and is not in the docs root. For a class's import path, arguments or defaults, read the source (`grep -rn "class <Name>" <checkout>`) and cite that file and line. Configuration options and their defaults are defined in a `config.yml` in the source tree.
6. Operators, hooks and sensors for other systems ship in provider packages. Each provider has its own docs root and its own changelog, separate from the core docs root, and which classes are core and which belong to a provider changes between versions. Cite a claim about a provider from that provider's docs. When the component table has no row for the provider, mark the claim 未查證.

## Using the checklist

`checklist.md` lists behaviour that changed between Airflow versions. These are the places where code written from memory most often matches the wrong version. Before you plan, write or review a change that touches Airflow, read the checklist and pick the items the change touches. For each one:

1. Search the project's release notes for the heading the item cites (`grep -nF "<heading>"`).
2. The heading is there: the change applies to the project's version. Read the passage, follow it, and cite its file and line.
3. The heading is not there: the change came after the project's version, so the earlier behaviour applies. Find the page under the docs root that documents the earlier behaviour and cite it; if you find none, mark the claim 未查證.

The checklist says where to look. It is not a citation. The evidence is the passage in the project's own version of the docs.

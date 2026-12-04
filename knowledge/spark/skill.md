# Spark knowledge pack

Consult this when a ticket's 知識包 line names Spark and you face a design or planning question about what the project's version of Spark can and cannot do. It is a reference, not a required step: for behaviour you can run and observe at that version, running it is enough.

It holds two things: how to find the official Spark docs for the project's version, and a checklist of behaviour that differs between versions (`checklist.md`, attached to this skill).

The version the project runs and where its docs are stored are not written here. Both come from the Spark row of the component table in the repository's `AGENTS.md`. That row's docs path is called the **docs root** below, and every path in this pack is relative to it.

## Finding the docs

1. Read the Spark row of the component table: version, docs root, conventions file. Read the conventions file when the row names one.
2. The docs root is a flat directory of Markdown pages. Start at `index.md`. The menus under `_data/` list the pages of each area, for example every SQL page. Find the page there instead of guessing a file name, because pages are added and renamed between versions.
3. Search, then read: `grep -rn "<term>" <docs root>` finds the page; open it and read the passage with line numbers. A citation is `<file relative to the docs root>:<line>`.
4. Migration guides: `migration-guide.md` lists one guide per module (core, SQL, Structured Streaming, MLlib, PySpark). Each guide has one section per upgrade, newest first, and each entry names the configuration that restores the earlier behaviour when there is one.
5. The docs root sits inside a checkout of the whole upstream repository at the project's version, so the source code is next to it. The PySpark docs are not in the docs root. They are reStructuredText under `../python/docs/source/`: a migration guide directory, a user guide and an API reference. `pyspark-migration-guide.md` in the docs root is only a pointer to them. The reference pages list names only; a function's arguments and behaviour are in its docstring in the Python source under `../python/pyspark/`, where `versionadded` and `versionchanged` say when it arrived and when it changed. A name that is not in the source of the project's version does not exist in that version.
6. Two references are generated when the docs are built and are not in the docs root: the built-in SQL functions and the `spark.sql.*` configuration table. For a SQL function, grep the checkout for its quoted name to find where it is registered and its usage text. For a SQL configuration key, grep the checkout for the key to find its definition, which gives its description, the version that introduced it and its default. Other configuration keys are in `configuration.md`.
7. A SQL function can exist while the Python function of the same name does not, and the reverse. Check each side separately: the SQL registry for SQL text, the Python source for the DataFrame API.
8. Connectors that ship with Spark (Kafka, JDBC, Avro, Hive tables and the file formats) have their own pages in the docs root. A table format or connector that does not ship with Spark, such as Iceberg, documents its Spark integration in its own project. Look its behaviour up in that component's docs, when the component table has a row for it.

## Using the checklist

`checklist.md` lists behaviour that changed between Spark versions. These are the places where code written from memory most often matches the wrong version. When a design or a change touches Spark, pick the items it touches. For each one:

1. Search the file the item names for the phrase it cites (`grep -nF "<phrase>"`).
2. The phrase is there: the change applies to the project's version. Read the passage and follow it.
3. The phrase is not there: the change came after the project's version, so the earlier behaviour applies. Look it up under the docs root.
4. When the item says a default is not the same in every version, read the default in the project's version, on the page or in the source as described above.

The checklist says where to look; it is not evidence. The evidence is the passage in the project's own version of the docs.

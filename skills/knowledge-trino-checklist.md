# Trino checklist

Behaviour that changed between Trino versions. Every item comes from the official release notes, which are one file per release under `release/` in the docs root. Its source is the phrase that states the change, quoted exactly so that `grep -rnF "<phrase>" <docs root>/release` finds it; the file it is found in is the release that made the change. How to use an item is in this skill's main file.

1. **Upserts.** Earlier: there is no `MERGE` statement, so an upsert is a `DELETE` and an `INSERT`. Later: `MERGE` exists, and each connector supports it from its own release on.
   Source: `release/`, phrase

   ```text
   Add support for {doc}`/sql/merge`.
   ```

2. **`from_unixtime` return type.** Later: `from_unixtime` and `from_unixtime_nanos` return `timestamp(p) with time zone`. Earlier: they return another type, so comparing or storing the result behaves differently.
   Source: `release/`, phrase

   ```text
   Change return type of {func}`from_unixtime` and {func}`from_unixtime_nanos` to `timestamp(p) with time zone`.
   ```

3. **Casting `row` to `json`.** Earlier: the cast produces a JSON array. Later: it produces a JSON object, and after that the option that restored arrays is removed.
   Source: `release/`, phrases

   ```text
   Change `row` to `json` cast to produce JSON objects instead of JSON arrays.
   Remove support for the deprecated `row` to `json` cast behavior, and remove the
   ```

4. **Renaming a table.** Later: `ALTER TABLE <qualified name> RENAME TO <unqualified name>` leaves the table in its schema. Earlier: it does not, so write the target name in full.
   Source: `release/`, phrase

   ```text
   Change behavior of `ALTER TABLE qualified_name TO unqualified_name` to leave
   ```

5. **`NULL` in a `NOT NULL` column.** Earlier: the engine does not reject the insert. Later: inserting `NULL` into a non-nullable column fails.
   Source: `release/`, phrase

   ```text
   Disallow inserting `NULL` into non-nullable columns.
   ```

6. **Materialized view staleness.** Earlier: `CREATE MATERIALIZED VIEW` has no `GRACE PERIOD` clause. Later: it has one, and a new materialized view created without it has an unlimited grace period.
   Source: `release/`, phrase

   ```text
   Add support for a `GRACE PERIOD` clause in the `CREATE MATERIALIZED VIEW`
   ```

7. **`any_value`.** Earlier: the aggregate does not exist; `arbitrary` does the same. Later: both exist.
   Source: `release/`, phrase

   ```text
   Add support for the {func}`any_value` aggregation function.
   ```

8. **Dynamic SQL.** Earlier: a statement built at run time needs `PREPARE` and then `EXECUTE`. Later: `EXECUTE IMMEDIATE` runs it in one statement.
   Source: `release/`, phrase

   ```text
   Add support for [EXECUTE IMMEDIATE](/sql/execute-immediate).
   ```

9. **Changing a column's type.** Earlier: no statement changes the type of an existing column. Later: `ALTER TABLE ... ALTER COLUMN ... SET DATA TYPE`, in the connectors that list it.
   Source: `release/`, phrase

   ```text
   Add support for `ALTER COLUMN ... SET DATA TYPE` statement.
   ```

10. **JSON functions.** Earlier: only the `json_extract` family. Later: `json_exists`, `json_query` and `json_value`, and after that `json_array` and `json_object`.
    Source: `release/`, phrases

    ```text
    Introduce `json_exists`, `json_query`, and `json_value` [JSON functions](/functions/json).
    Add the `json_array` and `json_object` [JSON functions](/functions/json).
    ```

11. **Reading an earlier Iceberg snapshot.** Earlier: the snapshot is written into the table name with `@`. Later: `FOR VERSION AS OF` and `FOR TIMESTAMP AS OF`, and the `@` form is deprecated.
    Source: `release/`, phrases

    ```text
    Add support for the `[VERSION | TIMESTAMP] AS OF` clause.
    Deprecate using synthetic `@`-based syntax for Iceberg snapshot access in
    ```

12. **Iceberg file format.** Later: a new Iceberg table is Parquet unless `iceberg.file-format` or the table's own property says otherwise. Earlier: the default is another format; the connector page states it.
    Source: `release/`, phrase

    ```text
    Change the default file format to Parquet. The `iceberg.file-format`
    ```

13. **Iceberg orphan files.** Earlier: the table procedure is `delete_orphan_files`. Later: `remove_orphan_files`.
    Source: `release/`, phrase

    ```text
    Rename the `delete_orphan_files` table procedure to `remove_orphan_files`.
    ```

14. **Hive connector name.** Earlier: `connector.name=hive-hadoop2`. Later: `connector.name=hive`, and after that the earlier name is removed.
    Source: `release/`, phrases

    ```text
    Rename `hive-hadoop2` connector to `hive`.
    Remove support for the deprecated `hive-hadoop2` connector name, requiring the
    ```

15. **Memory limit per node.** Earlier: `query.max-total-memory-per-node` is set next to `query.max-memory-per-node`. Later: the first is removed and only `query.max-memory-per-node` remains.
    Source: `release/`, phrase

    ```text
    `query.max-total-memory-per-node` is removed. Use `query.max-memory-per-node`
    ```

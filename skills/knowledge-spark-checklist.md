# Spark checklist

Behaviour that changed between Spark versions. Every item comes from the official migration guides. Its source is a file relative to the docs root and a phrase from the entry that states the change, quoted exactly so that `grep -nF` finds it. How to use an item is in this skill's main file.

1. **ANSI mode.** Whether an invalid cast, an arithmetic overflow or a division by zero returns NULL or raises depends on `spark.sql.ansi.enabled`, and its default is not the same in every version. What the mode covers has changed too. Earlier: with the mode on, reading a map value for a missing key raises. Later: it returns NULL. The page `sql-ref-ansi-compliance.md` gives the default and the full list of affected operations.
   Source: `sql-migration-guide.md`, phrase

   ```text
   Spark SQL always returns NULL result on getting a map value with a non-existing key
   ```

2. **Datetime patterns.** Earlier: patterns follow `java.text.SimpleDateFormat`, parsing is lenient, and an invalid pattern gives NULL. Later: Spark defines its own patterns (`sql-ref-datetime-pattern.md`), the whole input must match, and an invalid pattern fails. `spark.sql.legacy.timeParserPolicy` decides what happens when the two parsers disagree, and its default is not the same in every version.
   Source: `sql-migration-guide.md`, phrases

   ```text
   New implementation performs strict checking of its input.
   will fail if the specified datetime pattern is invalid
   ```

3. **Inserting into a table.** Earlier: any conversion that is a valid cast is allowed, and an out-of-range integer keeps only its low-order bits. Later: conversions follow the ANSI store assignment rules, so string to int is rejected and an out-of-range value raises. `spark.sql.storeAssignmentPolicy` controls it, separately from ANSI mode.
   Source: `sql-migration-guide.md`, phrase

   ```text
   the type coercion is performed as per ANSI SQL standard
   ```

4. **Nested CTE with the same name.** When an inner `WITH` reuses the name of an outer one, the outer definition wins, the inner one wins, or the query fails. `spark.sql.legacy.ctePrecedencePolicy` selects which, and its default is not the same in every version.
   Source: `sql-migration-guide.md`, phrase

   ```text
   is introduced to control the behavior for name conflicting in the nested WITH clause
   ```

5. **Adaptive query execution.** Earlier: off by default. Later: on by default, and shuffle partitions are coalesced at run time, so the number of partitions after a shuffle, and with it the number of output files, is no longer the configured shuffle partition number. `sql-performance-tuning.md` describes what it changes.
   Source: `sql-migration-guide.md`, phrase

   ```text
   `spark.sql.adaptive.enabled` is enabled by default
   ```

6. **`CREATE TABLE AS SELECT` into a location that has data.** Earlier: allowed. Later: it fails unless `spark.sql.legacy.allowNonEmptyLocationInCTAS` is set. With it set, the statement overwrites the location in some versions and appends to it in others.
   Source: `sql-migration-guide.md`, phrases

   ```text
   `CREATE TABLE AS SELECT` with non-empty `LOCATION` will throw `AnalysisException`
   is changed from OVERWRITE to APPEND when `spark.sql.legacy.allowNonEmptyLocationInCTAS` is set to `true`
   ```

7. **Nulls in CSV output.** Earlier: a null is written as a quoted empty string, `""`. Later: it is written as an empty field. Anything that reads the files back sees the difference.
   Source: `sql-migration-guide.md`, phrase

   ```text
   nulls are written as empty strings in CSV data source by default
   ```

8. **`INSERT INTO` with a column list.** Earlier: a column list shorter than the table fails. Later: the missing columns get their default value, or NULL when they have none.
   Source: `sql-migration-guide.md`, phrase

   ```text
   INSERT INTO commands with explicit column lists comprising fewer columns than the target table will automatically add the corresponding default values
   ```

9. **`array_insert` with a negative index.** Earlier: index -1 inserts before the last element. Later: index -1 inserts at the end of the array. The change arrived in a maintenance release, so check the project's exact version.
   Source: `sql-migration-guide.md`, phrase

   ```text
   the `array_insert` function is 1-based for negative indexes
   ```

10. **Subtracting dates and timestamps.** Earlier: `date1 - date2` and timestamp subtraction return `CalendarIntervalType`. Later: they return `DayTimeIntervalType`. `spark.sql.legacy.interval.enabled` restores the earlier type.
    Source: `sql-migration-guide.md`, phrase

    ```text
    the dates subtraction expression such as `date1 - date2` returns values of `DayTimeIntervalType`
    ```

11. **Schema inference for arrays in PySpark.** Earlier: `createDataFrame` infers the element type of an array from its first element only. Later: it merges the types of all elements.
    Source: `../python/docs/source/migration_guide/pyspark_upgrade.rst`, phrase

    ```text
    the schema of an array column is inferred by merging the schemas of all elements in the array
    ```

12. **Field order of `Row` in PySpark.** Earlier: `Row(b=1, a=2)` sorts its fields by name. Later: fields keep the order they were written in. Code that reads a `Row` by position depends on this.
    Source: `../python/docs/source/migration_guide/pyspark_upgrade.rst`, phrase

    ```text
    field names are no longer sorted alphabetically when constructing with named arguments
    ```

13. **Parameters in `SparkSession.sql`.** Earlier: the method has no parameter binding. Later: an `args` parameter binds named parameters. Read the method's docstring in the project's version for what `args` accepts.
    Source: `../python/docs/source/migration_guide/pyspark_upgrade.rst`, phrase

    ```text
    which provides binding of named parameters to their SQL literals
    ```

14. **pandas to Arrow conversion.** When pandas data is converted to Arrow with `spark.sql.execution.pandas.convertToArrowArraySafely` off, an integer overflow or a floating point truncation passes silently; with it on, it raises. Its default is not the same in every version.
    Source: `../python/docs/source/migration_guide/pyspark_upgrade.rst`, phrase

    ```text
    Arrow can perform safe type conversion when converting pandas.Series to an Arrow array during serialization
    ```

15. **One-time streaming trigger.** Earlier: `Trigger.Once` (`trigger(once=True)` in PySpark) processes everything available in one batch. Later: it is deprecated in favour of `Trigger.AvailableNow`, which processes everything available in several batches.
    Source: `ss-migration-guide.md`, phrase

    ```text
    `Trigger.Once` is deprecated, and users are encouraged to migrate from `Trigger.Once` to `Trigger.AvailableNow`
    ```

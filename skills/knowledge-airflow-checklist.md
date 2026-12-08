# Airflow checklist

Behaviour that changed between Airflow versions. Every item comes from the official release notes. Its source is a file relative to the docs root and the heading that states the change, quoted exactly so that `grep -nF` finds it. How to use an item is in this skill's main file.

1. **DAG schedule argument.** Earlier: `schedule_interval=` for a cron expression or timedelta, `timetable=` for a timetable object. Later: one `schedule=` argument takes all of them, and the two earlier arguments are deprecated.
   Source: `release_notes.rst`, heading

   ```text
   Deprecation of ``schedule_interval`` and ``timetable`` arguments (#25410)
   ```

2. **A timedelta schedule.** `schedule=timedelta(...)` is read either as data intervals or as plain trigger times. `[scheduler] create_delta_data_intervals` selects which, and its default is not the same in every version.
   Source: `release_notes.rst`, heading

   ```text
   ``DeltaTriggerTimetable`` for trigger-based scheduling (#47074)
   ```

3. **`execution_date` and `logical_date`.** Earlier: models carry `execution_date`. Later: the same models also carry `logical_date`, and after that `execution_date` is dropped entirely.
   Source: `release_notes.rst`, heading

   ```text
   Ease migration to Airflow 3
   ```

4. **DAG concurrency.** Earlier: `DAG(concurrency=...)` and `[core] dag_concurrency`. Later: `DAG(max_active_tasks=...)` and `[core] max_active_tasks_per_dag`.
   Source: `release_notes.rst`, heading

   ```text
   DAG concurrency settings have been renamed
   ```

5. **Task concurrency.** Earlier: the operator argument `task_concurrency`. Later: `max_active_tis_per_dag`.
   Source: `release_notes.rst`, heading

   ```text
   Task concurrency parameter has been renamed
   ```

6. **Trigger rule names.** Earlier: `none_failed_or_skipped` and `dummy`. Later: `none_failed_min_one_success` and `always`. Only the names changed.
   Source: `release_notes.rst`, headings

   ```text
   ``none_failed_or_skipped`` trigger rule has been deprecated
   Dummy trigger rule has been deprecated
   ```

7. **Sensor timeout.** Earlier: a sensor that times out is retried, so it can run for `timeout * (retries + 1)`. Later: it fails at `timeout` without retrying.
   Source: `release_notes.rst`, heading

   ```text
   If a sensor times out, it will not retry
   ```

8. **`try_number`.** Earlier: incremented on the worker when the task starts running. Later: set when the task is scheduled and unchanged while it runs; running a task by hand no longer increments it.
   Source: `release_notes.rst`, heading

   ```text
   ``try_number`` is no longer incremented during task execution (#39336)
   ```

9. **Dataset-triggered DAGs.** Earlier: dataset events that arrive while a DAG is paused or removed still trigger it once it is active again. Later: only events that occur while the DAG is active count.
   Source: `release_notes.rst`, heading

   ```text
   Datasets no longer trigger inactive DAGs (#38891)
   ```

10. **Params.** Earlier: DAG and task param defaults may be any Python object. Later: a default that is not JSON-serializable is deprecated and warns at parse time.
    Source: `release_notes.rst`, heading

    ```text
    Non-JSON-serializable params deprecated (#21135).
    ```

11. **XCom values.** Earlier: XCom values are pickled. Later: `[core] enable_xcom_pickling` defaults to `False` and values are JSON, which is stricter; raw bytes must be encoded first.
    Source: `release_notes.rst`, heading

    ```text
    The default value for ``[core] enable_xcom_pickling`` has been changed to ``False``
    ```

12. **Task timeouts.** Earlier: `except Exception` catches `AirflowTimeoutError`. Later: it inherits from `BaseException`, so `except Exception` no longer catches it.
    Source: `release_notes.rst`, heading

    ```text
    ``AirflowTimeoutError`` is no longer ``except`` by default through ``Exception`` (#35653).
    ```

13. **Import paths.** Module names lost their `_operator` suffix, and `DBApiHook` and `SQLSensor` moved out of core into a provider package. Confirm every import path against the source of the project's version before using it.
    Source: `release_notes.rst`, headings

    ```text
    Changes to import paths
    ``DBApiHook`` and ``SQLSensor`` have moved (#24836)
    ```

14. **Database commands.** Earlier: `airflow db init` and `airflow db upgrade`. Later: both are deprecated in favour of `airflow db migrate`, which does not create the default connections.
    Source: `release_notes.rst`, heading

    ```text
    The "db init", "db upgrade" commands and "[database] load_default_connections" configuration options are deprecated (#33136).
    ```

15. **Database settings.** Earlier: `sql_alchemy_conn` and the other database options are in `[core]`. Later: they are in `[database]`.
    Source: `release_notes.rst`, heading

    ```text
    Database configuration moved to new section (#22284)
    ```

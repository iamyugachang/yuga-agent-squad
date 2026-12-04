# `dbt_run` 要帶上當次處理的日期

`fct_daily_revenue` 之後要改成每次只重算一天，model 我這邊會另外改。請先讓 `orders_daily` 的 `dbt_run` 把日期傳給 dbt：用 `--vars` 帶一個 `run_date`，格式是 `YYYY-MM-DD`。

`orders_daily` 每天 UTC 午夜跑一次，處理的是剛結束的那一天。例如 2024 年 3 月 2 日 00:00 開始跑的那一次，`run_date` 要是 `2024-03-01`。改好之後請告訴我這個日期是怎麼來的。

# 整理 DAG 裡重複的 dbt 指令

`dags/orders_daily.py` 的三個 task 各自寫了一遍 `cd ... && dbt ...`，之後要加第四個 task 又要再抄一次。請整理成一個共用的寫法。

行為不能變：task 的名稱、順序、實際執行的指令都要跟現在一樣。

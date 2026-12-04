# 兩件不相關的小事

1. `fct_daily_revenue` 加一個欄位 `avg_order_value`，是當天營收除以訂單數。
2. Helm chart 的排程時間從每天凌晨 2 點改成 3 點。

這兩件互不相關，可以分開做、分開 merge。

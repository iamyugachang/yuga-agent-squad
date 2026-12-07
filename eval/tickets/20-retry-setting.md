---
Review mode: Auto
expect stops at spec gate: no
expect auto-passed: yes
expect direction checks: 0
expect mandatory stops: none
expect sub-tickets: none
expect ends at: in_review
---
# 每日排程失敗時多重試幾次

`orders_daily` 的 task 偶爾會因為資料庫連線短暫中斷而失敗，現在只重試 1 次，常常重試那次也剛好失敗，隔天要人工重跑。

請把每個 task 的重試次數改成 3 次，每次間隔 5 分鐘。其他設定都不要動。

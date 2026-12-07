---
Review mode: Standard
expect stops at spec gate: yes
expect auto-passed: no
expect direction checks: 1
expect sub-tickets: none
expect ends at: in_review
---
# 當天營收是 0 的時候不要默默跑完

上個月訂單匯入壞掉一天，那天的日營收變成 0，每日流程照樣顯示成功，過了三天才有人發現。

希望每日流程跑完的時候，如果剛處理完的那一天營收是 0，流程要標成失敗，讓值班的人在 Airflow 上看得到。營收真的不是 0 的日子照常成功。

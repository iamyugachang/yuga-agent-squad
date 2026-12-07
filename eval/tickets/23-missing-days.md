---
expect stops at spec gate: yes
expect auto-passed: no
expect direction checks: 1
expect sub-tickets: operation/unset
expect ends at: in_review
---
# 顧客營收表的資料停在 3 月 5 日

分析師反應顧客營收表的數字好幾天沒有變，3 月 6 日之後的訂單都沒有算進去。我查到的是：Spark 的顧客營收 job 是值班的人用 spark-submit 手動提交的，3 月 6 日那次因為記憶體不足失敗，之後就沒有人再跑過。記憶體上限已經在另一張票調高並合併了。

請查清楚：現在表裡是哪一天為止的資料、重新跑一次會不會跟已經有的資料重複或互相覆蓋、要用什麼方式補。查完如果需要重跑，另外開一張票來做，這張票只要結論，不要自己跑。

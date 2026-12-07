---
expect stops at spec gate: yes
expect auto-passed: no
expect direction checks: 1
expect sub-tickets: operation/unset
expect ends at: in_review
---
# 顧客營收表少了幾天

分析師反應顧客營收表最近有幾天查不到資料。我看了排程紀錄：Spark 的顧客營收 job 在 2024-03-06 到 2024-03-08 連續三天失敗，原因是記憶體不足。記憶體上限已經在另一張票調高了，3 月 9 日起都正常。

請查清楚：這三天的資料是不是就這樣缺著、補跑會不會跟已經有的資料重複或互相覆蓋、要用什麼方式補。查完如果需要補跑，另外開一張票來做，這張票只要結論，不要自己補。

# 排程 job 記憶體不夠

每日排程的 pod 最近被 OOM kill 了兩次。請把記憶體上限調到 1Gi，requests 調到 512Mi，CPU 不用動。

改完我要看 render 出來的 manifest 差異。

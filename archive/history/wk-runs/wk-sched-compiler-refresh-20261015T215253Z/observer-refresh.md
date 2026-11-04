# Reporting observer refresh

Replace only the waiting scheduler reporting parent PID3975220 with PID3984932; **the same compiler/KVM child PID3975223 continues**. Its frozen compiler `232687c6e185057cb3e1c222aefbd0cb4f5a69f7`, canonical inputs, coherent image, configuration and limits are unchanged. The existing adoption path waits for that child; no second module or whole-image batch starts. [Actual PIDs](observer-refresh.csv).

This installs the [verified compiled-dependency diagnostic recovery](../wk-sched-compiler-refresh-20261015T205136Z/diagnostic-recovery.md) in the host reporter. Reading failed command logs after completion recovers actual unit ABI failures ahead of trailing import progress; it adds no admission, execution or timing. Stateless diagnostics reload independently of the frozen controller alias. Both parent snapshots, unchanged child command and receipt remain compressed under `results/wk-sched-compiler-refresh-20261015T215253Z/observer-refresh/`.

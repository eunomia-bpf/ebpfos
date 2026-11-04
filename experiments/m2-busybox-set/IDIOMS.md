# Closure-complete idiom coverage

This pre-batch census is frozen. Current coverage is the WK join in [STATUS.md](STATUS.md): a function counts only when its entire call closure is compiled and stock-admitted, with no external native dependency. An unresolved target set or any unhandled blocking idiom in a callee excludes the root.

| Historical measurement | Result | Limitation |
|---|---|---|
| Canonical `20261006-2d3e88d9f` census | 101 / 21,462 configured-image symbols established (0.4706%); 54 supplied end-state closure-admission results | Evidence lower bound, not 21,361 measured rejections |
| Input scope | 20,965 LLVM IR functions; 497 image functions missing IR; 1,012 traced roots | A traced root or individually admitted leaf is not a complete closure |

Open at that checkpoint: blocking assembly, writes, pointer/type idioms, missing bodies and incomplete callback/static-call target sets. The traced roots `call_timer_fn`, `genius_detect`, `process_timeout` and `rcu_watching_snap_save` remained unmeasured. Whole eBPF boot and BusyBox execution were untested.

Evidence: [results/m2-linear-sha-round-20261007.tar.gz](../../results/m2-linear-sha-round-20261007.tar.gz) and [results/m2-closure-census-20261006.tar.gz](../../results/m2-closure-census-20261006.tar.gz). All per-function rows, idiom definitions, scope restrictions, later corrections and native-route history remain in the full record below.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#idioms).

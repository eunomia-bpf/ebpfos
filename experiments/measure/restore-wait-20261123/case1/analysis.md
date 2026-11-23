# Completed list-debug arms

Setup: c6426300d8, unchanged Native/AOT/application binaries, the retained
Linux DEBUG_LIST/LIST_HARDENED epoll component, nginx selected and PostgreSQL
and Redis peers. Jobs 2212–2215 each run the original/debug version for one
unchanged service window. All four receipts return zero, publish/restore one
entry, and load one actual trusted program, zero verified. Full per-metric
values/errors, host context and memory snapshots are in the adjacent CSVs.

| Image | Selected nginx throughput original / debug (req/s) | Selected p99 original / debug (ms) | Peer Pg throughput original / debug (TPS) |
|---|---:|---:|---:|
| Native | 33,279.28 / 31,919.37 | 24.61 / 30.02 | 1,367.72 / 1,454.76 |
| AOT | 28,799.56 / 29,323.55 | 35.69 / 20.67 | 1,379.47 / 1,425.22 |

Redis GET/SET and their p99, Pg p99 and mean latency are in cost-ratios.csv.
These are one window per version, not alternating pairs. Host load peaks
11.35 on Native and 36.22 on AOT; four-vCPU aggregate run-queue wait is
680.6–791.3 seconds over 342.5–375.1-second windows. The observed ratios
cannot isolate list-debug cost or establish a causal improvement.

Separate untimed AOT job 2216 stops nginx PID100 at the actual private Linux
__list_del_entry_valid_or_report JIT body. Injecting prev->next = entry+8
produces Linux's list_del corruption WARNING and the checker returns false.
The debugger restores the original eight bytes and explicitly forces true
at the caller return; both writes return OK. The guest completes. This is
detection plus debugger repair, not automatic recovery. The full witness,
kernel log, publication receipt and guest archive are retained here.
Debugger timings are excluded from the cost table. These five requested
arms are already executed, so no duplicate guest is queued.

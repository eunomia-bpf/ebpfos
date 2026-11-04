# RCU source selection: compiler-stage measurement — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 72/21,462 configured-image functions confirmed
closure-complete (0.3355%).** No new admission or paired case. The supplied
failed selections comprise **18 load-control contexts** and **one separate
RCU source-selection compiler attempt**. This is not a fresh measurement of
every unverified kernel function or the old broad rollout. This report retains
the first attempt; the [subsequent compiler review](USER-MEMORY-COMPILATION.md)
records section interpretation before MC, leaving seven unsupported sites.
The atomic metadata issue below is historical for that corrected retry;
neither attempt reaches load or KVM execution.

V `6abf0bf1` selects original `bpf_rcu_read_lock`, `get_task_cred` and
`bpf_rcu_read_unlock` from canonical Linux `2d3e88d9f`. The selected graph has
three IR definitions, twelve assembly sites and source CPU-local
`__preempt_count` storage. LLVM18.1.3 source/BTF extraction succeeds; assembly
lowering aborts with return code **-6**, before BPF code generation. Stock
admission and KVM execution were not attempted. This counts as one composed
selection, not three rejected roots or eight independent compiler failures.

M2 independently rebuilds the archived C++ LLVM/libbpf extractor and replays
selection against the saved matching linked IR and raw BTF. Selected original
`closure.bc`, `source-closure.tsv` and `types.h` reproduce byte-for-byte.
Original producer commands and the replay's command-label normalization are
retained; no producer output is overwritten. This is a host source-projection
check, not a fresh lowering, load, execution or semantic proof.

The actual unsupported diagnostics identify eight of twelve assembly sites:

| Cluster | Sites | Containing functions |
| --- | ---: | --- |
| GS-relative current-CPU preemption counter | 4 | `get_task_cred`, `bpf_rcu_read_lock`, `bpf_rcu_read_unlock` |
| Assembly scheduler-thunk call | 2 | `get_task_cred`, `bpf_rcu_read_unlock` |
| LOCK compare/exchange with `.smp_locks` metadata | 1 | `get_task_cred` |
| `ud2` trap | 1 | `get_task_cred` |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-rcu-read-side-closure-20261007.tar.gz (record)](../../archive/history/data/v-rcu-read-side-closure-20261007.tar.gz.md), [results/m2-rcu-stage-review-20261007.tar.gz (record)](../../archive/history/data/m2-rcu-stage-review-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#rcu-compilation).

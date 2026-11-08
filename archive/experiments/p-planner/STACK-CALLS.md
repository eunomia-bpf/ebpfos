# MC assembly CALL ABI (2026-10-06)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Matching 1,006-function cohort, 106,793 events, source `6531fb1b5`, native
variant `unified-db39f5fc`, LLVM18.1.3/Linux7.1.8:
**791/22/21 → 798/22/21** compiled / stock admitted / composed running.
Change: **+7 compiled, +0 admitted, +0 running**. No function newly passes load.

Both real KVM guests completed with exit0 and no console recovery, under the
shared KVM lock, four vCPUs and 2 GiB. All22 admitted objects are byte-identical
to the control; all22 bind together,21 are exercised,5,165 compiled calls,
zero native fallbacks, identical BusyBox output. Call totals vary with scheduling
(the control had4,410); that difference is not a function-count gain.
Kernel-image SHA256: `f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

| Newly compiled root | Stock result |
|---|---|
| `__local_bh_enable_ip` | Missing native BTF for `preempt_schedule_thunk` |
| `__queue_work` | Same |
| `d_alloc_parallel` | Same |
| `dput_to_list` | Same |
| `finish_dput` | Same |
| `try_to_wake_up` | Same |
| `alloc_pid` | Allocation kfunc permission denied |

The six CALL roots move from SP-constraint codegen failures to native-BTF
resolution. `alloc_pid` also moves from an LLVM18 `Invalid no_cfi record`
reader failure to compilation; this incidental reader outcome is reported
separately from the six opcode fixes. No previously compiled root regresses.
`sched_balance_softirq` now passes its CALL and stops at caller-held CLI/STI.
`switch_mm_irqs_off` retains its SP constraint failure and belongs to Q.

Raw: [results/p-stack-calls-20261006.tar.gz](../../results/p-stack-calls-20261006.tar.gz) (completed run archive).

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-stack-calls-20261006.tar.gz](../../results/p-stack-calls-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#stack-calls).

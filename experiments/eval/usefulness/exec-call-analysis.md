# Application gain survives while the revised predicate costs more per call

The existing agent [full-source memory proposal](source-analysis.md) is unchanged:
defer a populated shared anonymous-VMA merge only with one mm user, low map
count and sufficient remaining headroom. It is ordinary `mm/vma.c` code without
an extension hook; no scheduler policy is used. Verified bodies switch at the
original entry through Linux's own callers.

Two new ordinary native/policy pairs reverse guest and source-slot order:

| Configuration | Workers | Revised/original aggregate update cost, both pairs |
|---|---:|---:|
| Default locked | 1 | 1.0472 / 1.0006x |
| Default locked | 4 | 1.0110 / 1.2235x |
| Explicit unlock | 1 | 0.4016 / 0.4006x |
| Explicit unlock | 4 | 0.0503 / 0.0729x |

[Every case, including observed diagnostics](exec-call-ratios.csv),
[worker times/resources](exec-call-workers.csv), [case times](exec-call-cases.csv).
Ordinary unlocked one-worker cost falls 59.8–59.9%; four-worker cost per
aggregate update falls 92.7–95.0%. The latter is inverse aggregate throughput,
not per-operation latency. Whole commands including exec, warm-ups, COW,
fault probes and free have revised/original ratios 0.1946/0.2723.
[Command times](../overhead/exec-call-workloads.csv).
Only two ordinary pairs and one fixed sample/body/case/boot support this
workload-specific result; prior [unchanged-copy controls and variation](exec-analysis.md)
are retained separately, not newly repeated here.

Corrected per-call observations show revised false-return medians of 50 ns,
versus original 40/30 ns and native 30/30 ns for previous/next directions on all
four CPUs. Lower application cost therefore does not mean a faster predicate.
It is consistent with avoided downstream merge work; no lock/cache attribution
or broad application benefit follows. [Per-call method/limits](../overhead/exec-call-analysis.md).

Locked configurations have zero target calls and no demonstrated policy
benefit. Revised unlocked processes retain 33 VMAs while original/native have
31; all return to 29 after free, with zero selected user-page mappings.
Earlier fork-worker zero hits, threaded guard exclusion, larger-pool regressions
and fragmentation/ENOMEM after code rollback remain. Fixed/refusal/recovery
commands allocate fresh worker state; this is not same-allocation migration or
general state recovery. The initial observer argument-width mistake is retained
as four diagnostic guests and does not change these ordinary measurements.

Raw: `results/ev-eval-20261016-32/`.
[Setup](../overhead/exec-call-analysis.md), [runner](../exec_call_run.py), [reader](../exec_call_report.py).

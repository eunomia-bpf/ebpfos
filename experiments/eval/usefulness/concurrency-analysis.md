# The memory-policy gain does not generalize to these concurrent clients

The existing agent proposal changes ordinary `mm/vma.c` memory code without an
extension hook: defer merging compatible anonymous VMAs when the mm has one
user, map count is below 128 and sufficient VMA headroom remains. The full
source body is verified and switched at `is_mergeable_anon_vma` through Linux's
own callers. No scheduler or new policy is used here.

Two ordinary guest pairs retain all aggregate update costs:

| Case | Workers | Revised/original, both pairs |
|---|---:|---:|
| Locked processes | 1 | 0.999–1.597x |
| Locked processes | 4 | 1.132–1.362x |
| Locked threads | 1 | 1.014–1.023x |
| Locked threads | 4 | 1.020–1.038x |
| Unlocked processes | 1 | 1.002–1.017x |
| Unlocked processes | 4 | 1.028–1.478x |
| Unlocked threads | 1 | 0.940–1.467x |
| Unlocked threads | 4 | 1.006–1.018x |

[All comparisons](concurrency-ratios.csv), [case costs](concurrency-cases.csv),
[worker costs/resources](concurrency-workers.csv).
There is no demonstrated new policy benefit. Locked cases and unlocked fork
workers make zero selected-entry calls. Unlocked threads reach both compiled
bodies, but all returns are true with multiple mm users; the single-user guard
is inactive. One worker thread still shares the mm with waiting main. The
four-worker case has observed target calls on only CPUs 0 and 3.
[Coverage and snapshots](../coverage/concurrency-analysis.md).

This preserves the earlier [balanced single-process benefit](balanced-analysis.md):
59.8–61.8% lower unlocked update/COW batch cost, with unchanged-body and native
order controls. Different allocation/fork history and timing boundaries prevent
combining these cases into a concurrent speedup estimate. The earlier larger-pool
regressions and ENOMEM after code rollback also remain. New finite data/COW/
access checks pass, but do not broaden the workload benefit or establish safe
general state reversal. Only two ordinary pairs and one sample/body/case/pair;
no statistical or causal compiler-cost claim.

Raw: `results/ev-eval-20261016-30/`, six KVM guests.
[Exact setup and timing definitions](../overhead/concurrency-analysis.md),
[C client](sodium_concurrency.c), [runner](../concurrency_run.py), [reader](../concurrency_report.py).

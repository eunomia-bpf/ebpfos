# U — effect rules, 2026-10-09

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Completed canonical WK `181325Z`: **13,893 compiled / 2,809 own-body admitted /
2,584 closure-complete** of 20,965. Concurrent delta **+75 admitted / +47
closure-complete**, without exclusive U attribution. All original **14 U
regression bodies are restored**. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing closed record/link writer, core `init_rt_rq` (no new rule) | Recorded WK store rejection → **one targeted canonical-stock named admission / complete load**, 1,664-byte writable argument; **full WK delta pending** | **Incomplete**: separate native KVM completed 4,096 cases; matching L1 admitted the eBPF body, but the runner requested the wrong BTF name before execution (**zero eBPF cases**). 208 observations / 42 windows prepared. Failed attempts retained. Raw: [results/u-self-links-20261009.tar.gz](../../results/u-self-links-20261009.tar.gz); summary: [results/u-self-links-20261009/summary.json](../../results/u-self-links-20261009/summary.json). New narrow contracts frozen while testing the operator-approved typed-object memory model. |
| Retire per-variable CPU arrays; retain original Linux section and CPU-index signatures | **0 new functions**. Canonical stock four-vCPU KVM accepts the actual `.data..percpu` but rejects its pointer producer BTF (`Invalid type_id`); typed-base read/write admission is **open**. Standard kfunc returned-memory bounds start at the returned address, whereas GS returns a relocation delta; relabeling it would be unsound. No replacement representation; GS sites remain unresolved. **WK retirement delta pending** | **Not run: prerequisite failed.** Load-only controls: existing `this_cpu_off` read admitted, write rejected read-only, delta dereference rejected scalar. Assembly pass builds; seven host suites pass, including unchanged original scheduler bodies/signatures and ordinary-memory controls. Raw: [results/u-percpu-base-20261009.tar.gz](../../results/u-percpu-base-20261009.tar.gz); summary: [results/u-percpu-base-20261009/summary.json](../../results/u-percpu-base-20261009/summary.json); rule: `docs/idioms/per-cpu-pointers.md`. This continuation audits the upstream return contracts; no new execution or admission claim. Audit and four selected writer type-pass diagnostics: [results/u-next-effects-20261009.tar.gz](../../results/u-next-effects-20261009.tar.gz), [results/u-next-effects-20261009/summary.json](../../results/u-next-effects-20261009/summary.json). |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-self-links-20261009.tar.gz](../../results/u-self-links-20261009.tar.gz), [results/u-self-links-20261009/summary.json](../../results/u-self-links-20261009/summary.json), [results/u-percpu-base-20261009.tar.gz](../../results/u-percpu-base-20261009.tar.gz), [results/u-percpu-base-20261009/summary.json](../../results/u-percpu-base-20261009/summary.json).

[Full technical record and rounds](../../docs/history/2026-10-10-u-imports-rounds.md#status).

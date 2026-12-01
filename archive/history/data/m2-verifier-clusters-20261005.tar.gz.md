# m2-verifier-clusters-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-verifier-clusters-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 13,803,520 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The completed 6d/cabd oracle also replays unchanged at 751 / 19 / 17 / 16,
> 3,818 calls and divergence -1; its 21 recursion and five call-limit cases
> now have named classes, other 180→154. Its stage counts and admission names
> are identical. This is report replay of existing real KVM logs, not a new
> execution. Reporting-only movement: compiled/admitted/clean running 0/0/0.
> 53 reporting tests pass. Raw results/m2-verifier-clusters-20261005.tar.gz retains original
> wire logs, frozen inputs and reports before/after. Latest canonical pin and
> all live metadata artifacts remain unchanged. Removed Python paths: 0/82.

Recorded command/input/tool observations:

- `m2-verifier-clusters-20261005/producer-current/composed-guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026
- `m2-verifier-clusters-20261005/producer-current/composed-guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026
- `m2-verifier-clusters-20261005/producer-current/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-verifier-clusters-20261005/before/current/report/changes.tsv`: counts.before_failure.koperation_permission=24
- `m2-verifier-clusters-20261005/before/current/report/changes.tsv`: counts.before_failure.other_verifier_or_interleaved=3
- `m2-verifier-clusters-20261005/before/current/report/changes.tsv`: rows=29
- `m2-verifier-clusters-20261005/before/current/report/changes.tsv`: counts.before_stage.load=27
- `m2-verifier-clusters-20261005/before/current/report/changes.tsv`: counts.before_stage.resolve=2
- `m2-verifier-clusters-20261005/projection-report.log`: | lower | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
- `m2-verifier-clusters-20261005/projection-report.log`: Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-verifier-clusters-20261005/projection/report/import-hubs.tsv`.
- `m2-verifier-clusters-20261005/projection-report.log`: Full classes and per-function outcomes: `results/m2-verifier-clusters-20261005/projection/report/summary.json`, `results/m2-verifier-clusters-20261005/projection/report/end-to-end.tsv`.

The extract contains 103,305 observation/field/table rows from 61 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 78 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-verifier-clusters-20261005.tar.gz.001.csv](m2-verifier-clusters-20261005.tar.gz.001.csv), [m2-verifier-clusters-20261005.tar.gz.002.csv](m2-verifier-clusters-20261005.tar.gz.002.csv), [m2-verifier-clusters-20261005.tar.gz.003.csv](m2-verifier-clusters-20261005.tar.gz.003.csv), [m2-verifier-clusters-20261005.tar.gz.004.csv](m2-verifier-clusters-20261005.tar.gz.004.csv), [m2-verifier-clusters-20261005.tar.gz.005.csv](m2-verifier-clusters-20261005.tar.gz.005.csv), [m2-verifier-clusters-20261005.tar.gz.006.csv](m2-verifier-clusters-20261005.tar.gz.006.csv), [m2-verifier-clusters-20261005.tar.gz.007.csv](m2-verifier-clusters-20261005.tar.gz.007.csv), [m2-verifier-clusters-20261005.tar.gz.008.csv](m2-verifier-clusters-20261005.tar.gz.008.csv), [m2-verifier-clusters-20261005.tar.gz.009.csv](m2-verifier-clusters-20261005.tar.gz.009.csv), [m2-verifier-clusters-20261005.tar.gz.010.csv](m2-verifier-clusters-20261005.tar.gz.010.csv), [m2-verifier-clusters-20261005.tar.gz.011.csv](m2-verifier-clusters-20261005.tar.gz.011.csv), [m2-verifier-clusters-20261005.tar.gz.012.csv](m2-verifier-clusters-20261005.tar.gz.012.csv).

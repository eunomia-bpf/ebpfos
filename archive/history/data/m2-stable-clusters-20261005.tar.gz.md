# m2-stable-clusters-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-stable-clusters-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 4,071,424 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> M2's report adapter groups the observed last LLVM stack-trace lines without
> using their process addresses, dynamic-stack diagnostics without source-root
> names, and invalid no_cfi records without temporary unit paths. The complete
> raw reason remains in each function row. A stack-trace tail is an observation,
> not an inferred crash cause. The full source1009/current1062 projection each
> has six codegen stack-trace tails /three dynamic stacks /three lower no_cfi.
> 54 reporting tests pass; independent replay preserves every per-function row,
> stage total, stock admission and composed count. Compiled/admitted/running
> movement0/0/0. Raw results/m2-stable-clusters-20261005.tar.gz keeps the original
> completed KVM evidence, before/after reports and exact replay commands.
> Workstream I's fresh full current-cohort round is building its instrumented native
> image; it is not yet an admission/composed measurement. Kernel dd9 is unchanged.

Recorded command/input/tool observations:

- `m2-stable-clusters-20261005/before/producer-latest/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:01:43 UTC 2026
- `m2-stable-clusters-20261005/before/producer-latest/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:01:43 UTC 2026
- `m2-stable-clusters-20261005/before/producer-latest/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:01:43 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-stable-clusters-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.load=731
- `m2-stable-clusters-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.codegen=162
- `m2-stable-clusters-20261005/projection/report/end-to-end.tsv`: rows=1062
- `m2-stable-clusters-20261005/replay-0.log`: Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-stable-clusters-20261005/completed/report/import-hubs.tsv`.
- `m2-stable-clusters-20261005/replay-0.log`: Round `eb5439800166`; raw `results/m2-stable-clusters-20261005/completed/report`. Substituted 18, exercised 17, compiled calls 2099; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.
- `m2-stable-clusters-20261005/replay-0.log`: Full classes and per-function outcomes: `results/m2-stable-clusters-20261005/completed/report/summary.json`, `results/m2-stable-clusters-20261005/completed/report/end-to-end.tsv`.

The extract contains 20,693 observation/field/table rows from 69 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 104 regular files and read 93 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-stable-clusters-20261005.tar.gz.001.csv](m2-stable-clusters-20261005.tar.gz.001.csv), [m2-stable-clusters-20261005.tar.gz.002.csv](m2-stable-clusters-20261005.tar.gz.002.csv), [m2-stable-clusters-20261005.tar.gz.003.csv](m2-stable-clusters-20261005.tar.gz.003.csv).

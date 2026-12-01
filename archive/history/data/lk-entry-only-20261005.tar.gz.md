# lk-entry-only-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-entry-only-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 937,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **P/S/R entry-only handoff (2026-10-05):** LK's C++ layout census now counts
> source-caller and resumable members folded into reachable typed helpers as
> `inlined_entry`, with one copy per reachable program. The resumable two-source
> host control changes duplication 0.5 -> **1.0**, with global/folded 1/1 and
> 224 comparisons. Native byval controls remain intact. Actual P producer
> assembly bitcode is byte-identical; contracts and caller/nonexport refusals
> are unchanged. Raw `results/lk-entry-only-20261005.tar.gz`.

Recorded command/input/tool observations:

- `lk-entry-only-20261005/kvm-original-entry/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 11:17:45 UTC 2026
- `lk-entry-only-20261005/kvm-original-entry/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-entry-only-20261005/kvm-unique-entry/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 11:17:45 UTC 2026

Observed results (source statements, including failed attempts):

- `lk-entry-only-20261005/kvm-unique-entry/console.log`: I_TYPED_FAIL native differential result errno=22
- `lk-entry-only-20261005/native-context/commands.log`: linked native context root ABI or attach target mismatch: wide
- `lk-entry-only-20261005/public.tsv`: rows=3
- `lk-entry-only-20261005/public.tsv`: counts.kind.function=2
- `lk-entry-only-20261005/public.tsv`: counts.kind.license=1
- `lk-entry-only-20261005/calls.tsv`: counts.kind.import_boundary=3
- `lk-entry-only-20261005/calls.tsv`: counts.kind.compiled_direct=1
- `lk-entry-only-20261005/whole-layout.tsv`: rows=3

The extract contains 988 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 115 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-entry-only-20261005.tar.gz.001.csv](lk-entry-only-20261005.tar.gz.001.csv).

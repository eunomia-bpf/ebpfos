# q-switch-mm-selected-20261004.tar.gz

Recorded 2026-10-10 from `results/q-switch-mm-selected-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 2,879,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Three matching-image cuts exposed the remaining hub failures. The
> `switch_mm_irqs_off` cut lowered five sites and left six unmapped; codegen
> failed on `mov r8,%cr3` (0/1 objects, no verifier run). The two access-control
> roots also produced 0/2 objects: `handle_mm_fault` hit unsupported memcpy and
> named-register failures, while `arch_set_user_pkey_access` hit a WRPKRU
> `{ax}` constraint. Raw outputs are in
> `results/q-switch-mm-selected-20261004/run/` and
> `results/q-ac-pkey-selected-20261004/two-roots-coverage.tsv`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-switch-mm-selected-20261004/run/work/2506/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `q-switch-mm-selected-20261004/run/work/2506/codegen-unoptimized.log`: <inline asm>:1:2: error: invalid register/token name
- `q-switch-mm-selected-20261004/run/inventory/functions.tsv`: rows=20895
- `q-switch-mm-selected-20261004/run/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `q-switch-mm-selected-20261004/run/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `q-switch-mm-selected-20261004/run/native-btf-functions.txt`: tracefs_failed_creating
- `q-switch-mm-selected-20261004/run/native-btf-functions.txt`: tty_ldisc_failto
- `q-switch-mm-selected-20261004/driver.log`: total=1 bpf=0 verified=0

The extract contains 12,921 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 77 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [q-switch-mm-selected-20261004.tar.gz.001.csv](q-switch-mm-selected-20261004.tar.gz.001.csv), [q-switch-mm-selected-20261004.tar.gz.002.csv](q-switch-mm-selected-20261004.tar.gz.002.csv).

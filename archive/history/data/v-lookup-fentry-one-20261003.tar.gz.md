# v-lookup-fentry-one-20261003.tar.gz

Recorded 2026-10-10 from `results/v-lookup-fentry-one-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 3,223,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The current merged 999-function run has **31** invalid-access first failures:
> 27 scalar dereferences and four bounded-map offset failures, extracted from
> raw guest logs by `audit.py` into
> `results/v-preempt-balance-999-20261003/audit/`. For example,
> `recalc_sigpending_tsk` loads `t->signal` from a 4096-byte compatibility map
> at offset 1488; the verifier correctly treats the loaded bits as a scalar and
> rejects the following dereference at offset 80. The source pointer graph has
> an external call escape and a 1552-byte root, so its current finite stack
> mirror cannot supply that native pointer identity. `lookup_constant` has an
> unbounded string traversal and an unbound string argument; it also fails after
> a typed fentry trial (`results/v-lookup-fentry-one-20261003/`).

Recorded command/input/tool observations:

- `v-lookup-fentry-one-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-lookup-fentry-one-20261003/work/14139/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-lookup-fentry-one-20261003/work/14139/optimized.bc -o /workspaces/repository/results/v-lookup-fentry-one-20261003/objects/14139.o

Observed results (source statements, including failed attempts):

- `v-lookup-fentry-one-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-lookup-fentry-one-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-lookup-fentry-one-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-lookup-fentry-one-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-lookup-fentry-one-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-lookup-fentry-one-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-lookup-fentry-one-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-lookup-fentry-one-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,111 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [v-lookup-fentry-one-20261003.tar.gz.001.csv](v-lookup-fentry-one-20261003.tar.gz.001.csv), [v-lookup-fentry-one-20261003.tar.gz.002.csv](v-lookup-fentry-one-20261003.tar.gz.002.csv).

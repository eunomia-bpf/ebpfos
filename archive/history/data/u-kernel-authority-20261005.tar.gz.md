# u-kernel-authority-20261005.tar.gz

Recorded 2026-10-10 from `results/u-kernel-authority-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Kernel `aa8878771` now accepts the C++ kfunc include as the
> `EBPFOS_CUT_IMPORTS_INCLUDE` Kbuild input to its one syscall-hook set. The
> checked-in include remains the default. Using the reused U kernel build's
> `vmlinux` BTF and the recorded full cut bindings, C++ emitted 80 typed kfunc
> entries; both default and generated `imports-generated.o` builds passed.
> Kbuild's saved command lists the generated file as an input dependency. Raw
> include, report, build logs and command:
> `results/u-kernel-authority-20261005/`. The object build does not establish
> that a full kernel linked, booted, or admitted any new BPF program; the
> latest full unified compiler checkpoint remains 776/1,031 with stock
> admission and composed execution unmeasured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-kernel-authority-20261005/import-report.tsv`: rows=1507
- `u-kernel-authority-20261005/import-report.tsv`: counts.status.unsupported_return=728
- `u-kernel-authority-20261005/import-report.tsv`: counts.status.mutable_pointer_needs_effect=435
- `u-kernel-authority-20261005/import-report.tsv`: outcomes[1504].status=pointer_return_needs_lifetime
- `u-kernel-authority-20261005/import-report.tsv`: outcomes[1505].status=pointer_return_needs_lifetime
- `u-kernel-authority-20261005/import-report.tsv`: outcomes[1506].status=pointer_return_needs_lifetime

The extract contains 3,038 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-kernel-authority-20261005.tar.gz.001.csv](u-kernel-authority-20261005.tar.gz.001.csv).

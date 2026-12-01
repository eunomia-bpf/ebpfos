# u-void-authority-20261005.tar.gz

Recorded 2026-10-10 from `results/u-void-authority-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 962,560 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> BTF type ID zero denotes a void function result. The C++ classifier now
> continues through the ordinary argument checks for such imports, then keeps
> effect-unknown void calls out of the generated kfunc set. On the pinned 1,507
> imports, this resolves the old 728 `unsupported_return` first reasons into
> 590 mutable-pointer effects, 113 void results needing effect semantics, 12
> unsized pointers, two foreign pointers and one unsupported argument; ten
> aggregate returns remain unsupported. The generated 80-entry syscall include
> is byte-identical to the prior one, and the raw-tracepoint include still has
> zero registrations. Thus this improves the decision table without asserting
> that BTF alone can safely register lock, release, scheduling or IRQ effects.
> Raw reports: `results/u-void-authority-20261005/`. The latest full validated
> slot-form cohort remains **60/1,031 compiler candidates**, with admitted and
> composed counts unmeasured; compiled/admitted/composed movement from this
> classifier change is **0 / unmeasured / unmeasured**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-void-authority-20261005/bzimage-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#10)
- `u-void-authority-20261005/sized-import-report.tsv`: rows=1507
- `u-void-authority-20261005/sized-import-report.tsv`: counts.status.mutable_pointer_needs_effect=1025
- `u-void-authority-20261005/raw-import-report.tsv`: outcomes[1504].status=pointer_return_needs_lifetime
- `u-void-authority-20261005/raw-import-report.tsv`: outcomes[1505].status=pointer_return_needs_lifetime
- `u-void-authority-20261005/raw-import-report.tsv`: outcomes[1506].status=pointer_return_needs_lifetime

The extract contains 9,118 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-void-authority-20261005.tar.gz.001.csv](u-void-authority-20261005.tar.gz.001.csv).

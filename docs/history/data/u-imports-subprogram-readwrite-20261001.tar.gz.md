# u-imports-subprogram-readwrite-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-subprogram-readwrite-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 2,818,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> A focused unrestricted recursion for `generic_ro_fops` compiled both
> `kernel/locking/qspinlock.c` and `kernel/locking/mutex.c`, then stopped on
> five unadmitted writable globals; its 10 retained functions are global
> subprograms. Raw: `results/u-imports-cache-smoke-20261001/` and
> `results/u-imports-subprogram-readwrite-20261001/`. The unrestricted AIO
> expansion reached 118 further provider translation units in two rounds;
> the trial was interrupted before closure because its intermediate IR and
> provider set exhausted the shared build-space headroom. It is not included
> in the 37-object counts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/imports.tsv`: 3 data rows; columns: import, status
- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/frontier.tsv`: 10 data rows; columns: import
- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/state.tsv`: 5 data rows; columns: global, root
- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/recursion.tsv`: 1 data rows; columns: 1, /workspaces/repository/kernel/kernel/locking/qspinlock.c
- `u-imports-subprogram-readwrite-20261001/coverage.tsv`: 1 data rows; columns: unit, status, resolved_original_imports, remaining_original_imports, inline_asm_calls, x86_intrinsics

The extract contains 26 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-subprogram-readwrite-20261001.tar.gz.key-001.csv](u-imports-subprogram-readwrite-20261001.tar.gz.key-001.csv).

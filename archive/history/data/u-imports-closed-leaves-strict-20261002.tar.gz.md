# u-imports-closed-leaves-strict-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-closed-leaves-strict-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 123,637,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/P-CLOSED-LEAF-COMPILE-IN.md](../../archive/experiments/u-imports/P-CLOSED-LEAF-COMPILE-IN.md):

> Of 287 distinct candidate names, 12 closed C functions were compiled in;
> 261 slices retain external references, six indirect calls, four writable
> state, and four machine operations. The 12 remove 30 static donor-edge
> occurrences, including `time64_to_tm` (10), `__msecs_to_jiffies` (five),
> and `pid_task` (five). Four were also original P imports. Indirect calls
> through `fwnode` operation pointers remain unbound. No compiled
> export or native donor was bound, so these static edge counts are not runtime
> `D_L`. Raw candidate slices, statuses, and build logs:
> `results/u-imports-closed-leaves-strict-20261002/`; 37-object coverage and
> per-unit frontiers: `results/u-imports-closed-leaves-strict-37-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-closed-leaves-strict-20261002/closed-leaves.tsv`: rows=287
- `u-imports-closed-leaves-strict-20261002/closed-leaves.tsv`: counts.status.external_reference=261
- `u-imports-closed-leaves-strict-20261002/closed-leaves.tsv`: counts.status.indirect_call=6
- `u-imports-closed-leaves-strict-20261002/closed-leaves.tsv`: counts.status.machine_operation=4
- `u-imports-closed-leaves-strict-20261002.tar.gz:artifact-counts`: regular_files=1044
- `u-imports-closed-leaves-strict-20261002.tar.gz:artifact-counts`: member_bytes=640026211

The extract contains 1,458 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,044 regular files and read 380 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-closed-leaves-strict-20261002.tar.gz.001.csv](u-imports-closed-leaves-strict-20261002.tar.gz.001.csv).

# p-import-callable-generic-20261002.tar.gz

Recorded 2026-10-10 from `results/p-import-callable-generic-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 6,561,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-callable/summary.md](../../../docs/history/retired-archive/experiments/p-planner/import-callable/summary.md):

> The harness now derives unique provider names from
> `archive/experiments/p-planner/import-btf-checks.tsv` (or an explicitly supplied
> third-argument report). A rerun under
> `results/p-import-callable-generic-20261002/` produced the same seven live
> BTF IDs, load errors, verifier denials, and positive-control argument error.
> This removes the copied provider-name list from the guest loader; it does not
> change the independent-image limitation above.

Recorded command/input/tool observations:

- `p-import-callable-generic-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `p-import-callable-generic-20261002/guest.log`: calling kernel function __trace_set_current_state is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function alloc_pages_noprof is not allowed
- `p-import-callable-generic-20261002/qemu-exit-code.txt`: 1
- `p-import-callable-generic-20261002/guest.log`: [    2.539202] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-import-callable-generic-20261002/guest.log`: [    2.677223] kwatchdog (81) used greatest stack depth: 15584 bytes left
- `p-import-callable-generic-20261002/guest.log`: CALLABLE_SUMMARY attempted=7 missing=0 admitted=0 not_allowed=7 control_reached_args=1
- `p-import-callable-generic-20261002.tar.gz:artifact-counts`: regular_files=16
- `p-import-callable-generic-20261002.tar.gz:artifact-counts`: member_bytes=10134099

The extract contains 32 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-import-callable-generic-20261002.tar.gz.001.csv](p-import-callable-generic-20261002.tar.gz.001.csv).

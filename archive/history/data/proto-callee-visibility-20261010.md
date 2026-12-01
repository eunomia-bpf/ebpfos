# proto-callee-visibility-20261010

Recorded 2026-10-10 from `results/proto-callee-visibility-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 1,966,080 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/callee-visibility/README.md](../../../experiments/proto/archive/performance/callee-visibility/README.md):

> Raw commands, remarks, IR/stack/BPF/JIT diagnostics, KVM logs and samples
> (about 1.8 MiB). Image/library read in place; canonical IR/BTF unused.
> Full record and command.
> Call-boundary lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-callee-visibility-20261010/timing.txt.gz`: result name=opaque_4 cycles_per_iteration=14.923828 ticks_per_iteration=8.916016 samples=101 iterations=1024
- `proto-callee-visibility-20261010/timing.txt.gz`: result name=visible_4 cycles_per_iteration=14.794922 ticks_per_iteration=8.916016 samples=101 iterations=1024
- `proto-callee-visibility-20261010/timing.txt.gz`: result name=inlined_4 cycles_per_iteration=7.087891 ticks_per_iteration=3.609375 samples=101 iterations=1024
- `proto-callee-visibility-20261010/timing.txt.gz`: result name=inlined_16 cycles_per_iteration=31.103516 ticks_per_iteration=19.593750 samples=101 iterations=1024
- `proto-callee-visibility-20261010:artifact-counts`: regular_files=39
- `proto-callee-visibility-20261010:artifact-counts`: member_bytes=1842131

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-callee-visibility-20261010.001.csv](proto-callee-visibility-20261010.001.csv).

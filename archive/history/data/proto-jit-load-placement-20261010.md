# proto-jit-load-placement-20261010

Recorded 2026-10-10 from `results/proto-jit-load-placement-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 2,256,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/jit-load-placement/README.md](../../../experiments/proto/archive/performance/jit-load-placement/README.md):

> Raw compressed KVM/verifier logs, samples, IR/stack/object/JIT/address diagnostics
> (about 2 MiB); `results.json.gz` includes paired spreads/backedges/shapes.
> Canonical inputs stay in place.
> Full record, command and alignment follow-up.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-jit-load-placement-20261010/console-report.txt.gz`: "processed": 49427,
- `proto-jit-load-placement-20261010/console-report.txt.gz`: "processed": 49445,
- `proto-jit-load-placement-20261010/results.json.gz`: verification.r0.inline_cold[0].total_states=596
- `proto-jit-load-placement-20261010/timing.txt.gz`: result replica=7 cohort=cold name=outlined_cold cycles_per_iteration=109.760742 ticks_per_iteration=75.560547 samples=101 iterations=4096
- `proto-jit-load-placement-20261010:artifact-counts`: regular_files=59
- `proto-jit-load-placement-20261010:artifact-counts`: member_bytes=2058194

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-jit-load-placement-20261010.001.csv](proto-jit-load-placement-20261010.001.csv).

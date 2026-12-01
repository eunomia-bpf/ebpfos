# u-percpu-logical-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-logical-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-logical-20261011.md](../../archive/experiments/u-imports/percpu-logical-20261011.md):

> Raw: `results/u-percpu-logical-20261011/`, compressed and retained. LLVM
> 18.1.3/pahole 1.31; candidate image `7dabaf9b7d45`, native canonical image
> `b068d04e3e74`, configuration `758a32380d2a`; limits unchanged. The candidate
> includes the existing private instruction-family storage carrier, excluded
> from the gitlink. Canonical IR/BTF/images were read in place. The executed
> source family is a diagnostic, not execution of the timer bodies.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-logical-20261011/diagnostics-prerepair/build-all-2.log.gz`: source assembly-requirements error: unlowered x86 assembly: segmented opcode=OR8mr; typed CPU/context storage binding required in store_test
- `u-percpu-logical-20261011/diagnostics-prerepair/build-all-2.log.gz`: 6373 assembly-requirements error: unlowered x86 assembly: segmented opcode=OR16mi; typed CPU/context storage binding required in hrtimer_run_queues at line 2158967751
- `u-percpu-logical-20261011/diagnostics-prerepair/host.log.gz`: AssertionError: ('and32', 0, 0, 1)
- `u-percpu-logical-20261011/final/additional/control-final.log.gz`: ARITH_CASE name=partial_pointer_store admitted=0 errno=13 executed=0
- `u-percpu-logical-20261011/final/additional/control-final.log.gz`: ARITH_CASE name=negative_offset admitted=0 errno=22 executed=0
- `u-percpu-logical-20261011/final/additional/control-final.log.gz`: ARITH_CASE name=unsupported_flag admitted=0 errno=22 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 503 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-logical-20261011.tar.gz.001.csv](u-percpu-logical-20261011.tar.gz.001.csv).

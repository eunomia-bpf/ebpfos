# p-locked-xor-20261011.tar.gz

Recorded 2026-10-10 from `results/p-locked-xor-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/locked-xor-20261011.md](../../../experiments/p-asm-files/locked-xor-20261011.md):

> Counts, original bodies,
> paired records, controls
> and all 120 extents cite
> `results/p-locked-xor-20261011/`, archived as `results/p-locked-xor-20261011.tar.gz`.
> LLVM 18.1.3; KVM image built from kernel `739db8dfb` plus the two-file
> locked-XOR patch published in `743b4ca42`; unchanged verifier limits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-locked-xor-20261011/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-locked-xor-20261011/assembly-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-locked-xor-20261011/assembly-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-locked-xor-20261011/matrix-matrix.txt.gz`: BITS_CASE name=outside_stack admitted=0 expected=0 errno=13 executed=0
- `p-locked-xor-20261011/matrix-matrix.txt.gz`: BITS_CASE name=scratch_native admitted=1 expected=1 errno=0 executed=0
- `p-locked-xor-20261011/matrix-matrix.txt.gz`: BITS_CASE name=scratch_native_local admitted=1 expected=1 errno=0 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 570 regular files and read 376 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-locked-xor-20261011.tar.gz.001.csv](p-locked-xor-20261011.tar.gz.001.csv), [p-locked-xor-20261011.tar.gz.002.csv](p-locked-xor-20261011.tar.gz.002.csv).

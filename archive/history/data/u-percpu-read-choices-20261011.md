# u-percpu-read-choices-20261011

Recorded 2026-10-10 from `results/u-percpu-read-choices-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-read-choices-20261011.md](../../archive/experiments/u-imports/percpu-read-choices-20261011.md):

> Raw: `results/u-percpu-read-choices-20261011/final/`, compressed and retained.
> The runner checks only these two canonical bodies and the existing instruction
> family. Both compiler arms use identical prepared inputs/BTF, with recorded
> plugin identities. Candidate image `7dabaf9b7d45` (L1 **a79e8e343**) reuses the
> existing private per-CPU storage carrier; native image `b068d04e3e74` runs
> separately. LLVM 18.1.3/pahole 1.31; verifier limits unchanged. Canonical
> IR/BTF/images are read in place. This is execution of the source instruction
> family, not execution of the rejected clock bodies.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-read-choices-20261011/final/diagnostics_host-retry.log.gz`: CPU_EFFECT_FAILED check=91
- `u-percpu-read-choices-20261011/final/diagnostics_1245-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-read-choices-20261011/final/diagnostics_1248-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-read-choices-20261011/final/diagnostics_source-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-read-choices-20261011/final/candidate/matrix.txt.gz`: CPU_CASE name=selected_struct_write admitted=1 errno=0 instructions=6 executed=0
- `u-percpu-read-choices-20261011/final/candidate/matrix.txt.gz`: CPU_CASE name=missing_write_authority admitted=0 errno=13 instructions=6 executed=0
- `u-percpu-read-choices-20261011/final/candidate/matrix.txt.gz`: CPU_CASE name=scalar_pointer_store admitted=0 errno=13 instructions=6 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 191 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-read-choices-20261011.001.csv](u-percpu-read-choices-20261011.001.csv).

# v-pure-results-20261010.tar.gz

Recorded 2026-10-10 from `results/v-pure-results-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 24,141,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: bound public results (three affected core units, frozen compilers, host checks, separate KVM logs and missing-global failure), results/v-type-next-20261010.tar.gz (two affected WK units/stages, frozen compilers, host checks, separate KVM logs, target-order failure and restricted input samples), nested tables, scalar ABI, packed tables, aggregate returns, packed-read diagnostic, frozen reads.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-pure-results-20261010/baseline-adjust_scalar_min_max_vals/codegen.log`: error: kernel-src/kernel/bpf/verifier.c:15589:22: in function adjust_scalar_min_max_vals i32 (ptr, ptr, ptr, ptr): only small returns supported
- `v-pure-results-20261010/baseline-adjust_scalar_min_max_vals/codegen.log`: error: kernel-src/kernel/bpf/verifier.c:14767:6: in function adjust_scalar_min_max_vals i32 (ptr, ptr, ptr, ptr): A call to built-in function '__multi3' is not supported.
- `v-pure-results-20261010/baseline-exact-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-pure-results-20261010.tar.gz:artifact-counts`: member_bytes=48610378
- `v-pure-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `v-pure-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=24

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 180 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-pure-results-20261010.tar.gz.001.csv](v-pure-results-20261010.tar.gz.001.csv).

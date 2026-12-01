# v-memory-inline-attribute-20261011

Recorded 2026-10-10 from `results/v-memory-inline-attribute-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v memory inline attribute 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-memory-inline-attribute-20261011/differential.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-memory-inline-attribute-20261011/scoped-lower.log`: {"arm": "baseline", "function": "update_iter", "stage": "codegen", "message": "error: kernel-src/kernel/kallsyms.c:629:12: in function update_iter i32 (ptr, i64): 0x585928257030: i64 = GlobalAddress<ptr @ftrace_mod_get_kallsym> 0, kernel-src/kernel/kallsyms.c:629:12 @[ kernel-src/kernel/kallsyms.c:713:6 @[ kernel-src/kernel/kallsyms.c:728:10 ] ] too many arguments\n\n", "compiled": false, "input_sha256": "91a2076dcb0f83794711848213f879052af2d75336e0fa73b5a498c457fe86f1"}
- `v-memory-inline-attribute-20261011/control-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-inline-attribute-20261011/candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-inline-attribute-20261011/differential-unoptimized-writer/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-memory-inline-attribute-20261011/differential-unoptimized-writer/stock-verifier.log`: R1 invalid mem access 'mem_or_null'
- `v-memory-inline-attribute-20261011/differential-unoptimized-writer/stock-verifier.log`: processed 184 insns (limit 1000000) max_states_per_insn 1 total_states 9 peak_states 9 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 91 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-memory-inline-attribute-20261011.001.csv](v-memory-inline-attribute-20261011.001.csv).

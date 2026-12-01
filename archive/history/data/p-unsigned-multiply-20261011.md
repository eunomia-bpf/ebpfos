# p-unsigned-multiply-20261011

Recorded 2026-10-10 from `results/p-unsigned-multiply-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p unsigned multiply 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-unsigned-multiply-20261011/scoped/previous/assembly-requirements.log.gz`: error: unlowered x86 assembly: opcode=MUL32r; unsupported opcode (semantics or KOperation required): MUL32r in __const_udelay at line 4760
- `p-unsigned-multiply-20261011/initial-family/codegen.log`: error: couldn't allocate output register for constraint '{ax}' at line 2147499727
- `p-unsigned-multiply-20261011/canonical-load-only-family/bpf-execution.log`: WRITE_RUN_ERROR function=0 seed=0 error=-524 result=0 errno=524
- `p-unsigned-multiply-20261011/canonical-load-only-family/bpf-verifier.log`: processed 536 insns (limit 1000000) max_states_per_insn 1 total_states 29 peak_states 29 mark_read 0
- `p-unsigned-multiply-20261011/family/admission-verifier.log`: processed 536 insns (limit 1000000) max_states_per_insn 1 total_states 29 peak_states 29 mark_read 0
- `p-unsigned-multiply-20261011/memory-gate-family/codegen.log`: error: couldn't allocate output register for constraint '{ax}' at line 2147499273
- `p-unsigned-multiply-20261011/memory-gate-family/codegen.log`: error: couldn't allocate output register for constraint '{ax}' at line 2147498791
- `p-unsigned-multiply-20261011/memory-gate-family/codegen.log`: error: couldn't allocate output register for constraint '{ax}' at line 2147500233

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-unsigned-multiply-20261011.001.csv](p-unsigned-multiply-20261011.001.csv).

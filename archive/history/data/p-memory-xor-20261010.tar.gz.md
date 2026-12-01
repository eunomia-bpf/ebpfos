# p-memory-xor-20261010.tar.gz

Recorded 2026-10-10 from `results/p-memory-xor-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> LOCK diagnosis raw/CSV: only WK's 109 first-failure logical-memory originals were inspected in C++; no full compile/load batch and no original execution. The opcode-only cluster had hidden the MC LOCK flag, so the unlocked-XOR candidate touched none of the 19 XOR failures. Its compiler/kernel changes were removed. Its separate native/BPF KVM comparison covers only local, unprefixed instructions, not atomicity, the originals or WK gains. Raw retains both candidate patches, failed setup logs, final KVM logs and the diagnostic source/controls. LLVM 18.1.3; candidate image built from kernel `39766d799` plus the archived local-XOR descriptor patch, without verifier changes; stock family processed 464 instructions. All-120 results remain the preceding string-port run, unchanged by this diagnostic-only step.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-memory-xor-20261010/differential/admission-bounds-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-memory-xor-20261010/differential/admission-bounds-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-memory-xor-20261010/host-control-check.log`: 36/36 MC prefix controls passed; original IR byte-identical around every requirement query
- `p-memory-xor-20261010/differential/admission-null-verifier.log`: R1 invalid mem access 'scalar'
- `p-memory-xor-20261010/differential/admission-null-verifier.log`: processed 3 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-memory-xor-20261010/logical-targets.json`: [108].admitted=false
- `p-memory-xor-20261010/logical-targets.json`: [108].own_body_admitted=false
- `p-memory-xor-20261010/logical-targets.json`: [108].own_body_verdict=not_compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-memory-xor-20261010.tar.gz.001.csv](p-memory-xor-20261010.tar.gz.001.csv).

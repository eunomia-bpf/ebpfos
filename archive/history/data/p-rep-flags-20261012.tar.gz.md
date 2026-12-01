# p-rep-flags-20261012.tar.gz

Recorded 2026-10-10 from `results/p-rep-flags-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/rep-flags-20261012.md](../../../experiments/p-asm-files/rep-flags-20261012.md):

> Raw: `results/p-rep-flags-20261012/` (retained compressed as `results/p-rep-flags-20261012.tar.gz`); key CSV. Native Linux 7.1.8 #10 runs separately from private L1 Linux 7.1.8 #9; exact image hashes/config and commands are in the raw. The L1 image reuses exported `3fde97bea` plus published P overlays and this generated header. Canonical IR/BTF/images were read in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `results/p-rep-flags-20261012/family/admission-bounds-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `results/p-rep-flags-20261012/family/admission-bounds-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `results/p-rep-flags-20261012/compiler-source-hashes.json`: abi_debug_pass.cpp=e109caa7b3522d3592ec19eb03b1332ca263078767b4ddc9714bdf82d86c6bb7
- `results/p-rep-flags-20261012/compiler-source-hashes.json`: btf_container_pass.cpp=d89aa991b5f1c92e4594beeeaa658323c4985fefb2f6e11fb7ba966e4006cd26
- `results/p-rep-flags-20261012/compiler-source-hashes.json`: btf_type_pass.cpp=0f62fb66710054d76c18f22659edd6bb9aeaf09f43aa27723c4a340d88295e35
- `results/p-rep-flags-20261012/family/admission-source-bounds-verifier.log`: processed 6 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `results/p-rep-flags-20261012/family/bpf-verifier.log`: processed 989 insns (limit 1000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0
- `results/p-rep-flags-20261012/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#9)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-rep-flags-20261012.tar.gz.001.csv](p-rep-flags-20261012.tar.gz.001.csv).

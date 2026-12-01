# p-native-call-declarations-20261013

Recorded 2026-10-10 from `results/p-native-call-declarations-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-call-declarations-20261013.md](../../../experiments/p-asm-files/native-call-declarations-20261013.md):

> Priority before selection: WK `140427Z` lists `do_arch_prctl_64` and both preemption thunks at **841 overlapping BusyBox closures**; P-owned admission losses 0. The prior bulk boolean entry exposed an inline-frame width abort; matching C debug/BTF boolean encodings now permit LLVM `i1` without changing the exact graph checks. The actual canonical body prepares again, but differing frames, DF and CPU-storage requirements remain. The source-profile body clears both CALL sites and stops at GS `current_task`; neither body emits or admits.
> The rule declares only missing registered `void()` targets with a unique image prototype and MC CALL relocation on the full-width RSP constraint surface. Existing code checks instructions, effects, DF and stack identity; no new lifting/KOperation/verifier rule or manufactured stack result. Concurrent `f90f92f86` captured the shared hook without its new header; this commit supplies the verified dependency and retains V's changes. Key CSV.
> Compressed raw `results/p-native-call-declarations-20261013/` retains the initial failures, 20 final host controls, paired frozen compilers, source/canonical checks and publication-gap evidence. No guest or full batch was started. WK handoff stays `.build/p-native-core-boundaries-20261013/image`, SHA `278cb70f36ce` (207 declared / 150 registered / 57 unavailable); full-run effect pending.

Recorded command/input/tool observations:

- `p-native-call-declarations-20261013/boolean-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-call-declarations-20261013/baseline-types.so -passes=ebpfos-native-set,verify /tmp/p-native-call-declarations-20261013/boolean-before/source.bc -o /tmp/p-native-call-declarations-20261013/boolean-before/import.bc
- `p-native-call-declarations-20261013/canonical-before-binding.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-call-declarations-20261013/baseline-types.so -passes=ebpfos-native-set,default<O2>,ebpfos-native-set,verify /tmp/p-native-call-declarations-20261013/canonical.bc -o /tmp/p-native-call-declarations-20261013/canonical-before.bc

Observed results (source statements, including failed attempts):

- `p-native-call-declarations-20261013/after-0-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in do_arch_prctl_64
- `p-native-call-declarations-20261013/plugin-build.log.gz`: /tmp/p-native-call-declarations-20261013/source/tools/componentizer/btf_type_pass.cpp:793:14: error: redefinition of 'assemblyDeclarations'
- `p-native-call-declarations-20261013/boolean-after-final.log.gz`: boolean object/register width exact-frame import PASS
- `p-native-call-declarations-20261013/boolean-after-final.log.gz`: source-encoding refusal PASS
- `p-native-call-declarations-20261013/canonical-before-0-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in do_arch_prctl_64
- `p-native-call-declarations-20261013/boolean-before-final.log.gz`: boolean object/register width baseline refusal PASS
- `p-native-call-declarations-20261013/canonical-after-0-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in do_arch_prctl_64

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 87 regular files and read 72 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-call-declarations-20261013.001.csv](p-native-call-declarations-20261013.001.csv).

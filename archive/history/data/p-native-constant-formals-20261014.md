# p-native-constant-formals-20261014

Recorded 2026-10-10 from `results/p-native-constant-formals-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-constant-formals-20261014.md](../../../experiments/p-asm-files/native-constant-formals-20261014.md):

> WK: new compiler, unchanged `.build/p-native-binding-bulk-20261014/scalar-loads/image`
> SHA4ea1f49743d1 and `native-projected-loads-20261014.def`.
> V keeps caller/pointee typing;SC keeps indirect/code-value closure.
> Raw `results/p-native-constant-formals-20261014/` retains compressed commands,
> initial failures, final controls/compiler pairs and KVM output. Two P build roots;
> no canonical copy or separate whole-image batch. Raw remains after push.

Recorded command/input/tool observations:

- `p-native-constant-formals-20261014/final-import-6451.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-constant-formals-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-constant-formals-20261014/units-source/6451.bc -o /tmp/p-native-constant-formals-20261014/lowered-after/6451/native-final.bc
- `p-native-constant-formals-20261014/final-import-4504.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-constant-formals-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-constant-formals-20261014/units-source/4504.bc -o /tmp/p-native-constant-formals-20261014/lowered-after/4504/native-final.bc
- `p-native-constant-formals-20261014/final-import-6452.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-constant-formals-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-constant-formals-20261014/units-source/6452.bc -o /tmp/p-native-constant-formals-20261014/lowered-after/6452/native-final.bc

Observed results (source statements, including failed attempts):

- `p-native-constant-formals-20261014/final-import-6451.log.gz`: LLVM ERROR: native-set __timekeeping_advance: source ABI differs from matching-image FUNC_PROTO
- `p-native-constant-formals-20261014/publication-anchor-failure.log.gz`: AssertionError: ('tools/componentizer/whole_kernel/batch_units.cpp', '      // The declaration may have no debug scope below.\n', 0)
- `p-native-constant-formals-20261014/final-import-6451.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-constant-formals-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-constant-formals-20261014/units-source/6451.bc -o /tmp/p-native-constant-formals-20261014/lowered-after/6451/native-final.bc
- `p-native-constant-formals-20261014/final-import-6451.log.gz`: #8 0x00007aca86a91ecd (anonymous namespace)::NativeSet::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-constant-formals-20261014/lowered-after/4316/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-constant-formals-20261014/lowered-after/4316/native.bc", "-o", "/tmp/p-native-constant
- `p-native-constant-formals-20261014/constant-formals-family/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-constant-formals-20261014/constant-formals-family/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 250 regular files and read 145 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-constant-formals-20261014.001.csv](p-native-constant-formals-20261014.001.csv).

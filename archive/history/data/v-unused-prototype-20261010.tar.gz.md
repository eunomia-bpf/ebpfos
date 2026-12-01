# v-unused-prototype-20261010.tar.gz

Recorded 2026-10-10 from `results/v-unused-prototype-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 15,122,432 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md](../../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md):

> Raw: `results/v-unused-prototype-20261010/`, retained compressed as
> v-unused-prototype-20261010.tar.gz.
> Key CSV includes final verdicts and the
> excluded selection, metadata assertion, native-attribute and transport
> diagnostics. The archive retains commands, exact objects and KVM logs.

Recorded command/input/tool observations:

- `v-unused-prototype-20261010/annotation-iterator-failure.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/types.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/abi.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/subprograms.so -passes=ebpfos-btf-types,ebpfos-abi-debug,ebpfos-scalar-arg-packets,ebpfos-component-subprograms,verify /workspaces/repository/results/v-unused-prototype-2026
- `v-unused-prototype-20261010/host-address/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-unused-prototype-20261010/host-address/returned-caller-first-ir.log`: !29 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-unused-prototype-20261010/annotation-iterator-failure.log`: opt-18: /usr/lib/llvm-18/include/llvm/Support/Casting.h:692: auto llvm::cast_if_present(const Y &) [X = llvm::DINode, Y = llvm::MDOperand]: Assertion `isa<X>(Val) && "cast_if_present<Ty>() argument of incompatible type!"' failed.
- `v-unused-prototype-20261010/focused-kvm.log`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `v-unused-prototype-20261010/annotation-iterator-failure.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/types.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/abi.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/v-unused-prototype-20261010/subprograms.so -passes=ebpfos-btf-types,ebpfos-abi-debug,ebpfos-scalar-arg-packets,ebpfos-component-subprograms,verify /workspaces/repository/results/v-unused-prototype-20261010/trace-0-driver.bc -o /workspaces/repository/results/v-unused-prototype-20261010/trace-0-fixed.bc
- `v-unused-prototype-20261010/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=4 instructions=43
- `v-unused-prototype-20261010.tar.gz:artifact-counts`: member_bytes=38188937
- `v-unused-prototype-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6
- `v-unused-prototype-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=22

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,555 regular files and read 798 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-unused-prototype-20261010.tar.gz.001.csv](v-unused-prototype-20261010.tar.gz.001.csv).

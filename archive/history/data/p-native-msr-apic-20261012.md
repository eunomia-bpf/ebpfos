# p-native-msr-apic-20261012

Recorded 2026-10-10 from `results/p-native-msr-apic-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native msr apic 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-irq-flags-20261012/btf-types.so -passes=ebpfos-native-set,verify /tmp/p-native-msr-apic-20261012/canonical-msr-scope.bc -disable-output

Observed results (source statements, including failed attempts):

- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: LLVM ERROR: native inline native_read_msr_safe: original body is not a single zero-argument scalar boundary
- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-irq-flags-20261012/btf-types.so -passes=ebpfos-native-set,verify /tmp/p-native-msr-apic-20261012/canonical-msr-scope.bc -disable-output
- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: #8 0x00007a4b41455a4e (anonymous namespace)::restoreNativeInlineFrames(llvm::Module&, ebpfos::ImageTypes&, ebpfos::native_set::List const&, unsigned int&) btf_type_pass.cpp:0:0
- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: #9 0x00007a4b4144efa2 (anonymous namespace)::NativeSet::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-msr-apic-20261012/prior-argument-frame-refusal.log.gz`: #10 0x00007a4b4144edac llvm::detail::PassModel<llvm::Module, (anonymous namespace)::NativeSet, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-msr-apic-20261012/linux-zoffset-symbols.log.gz`: 00000000002babd0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-msr-apic-20261012.001.csv](p-native-msr-apic-20261012.001.csv).

# sc-native-void-20261012

Recorded 2026-10-10 from `results/sc-native-void-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md):

> # Original void inline boundaries
>
> Raw: `results/sc-native-void-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Restore complete zero-argument void inline source frames | 0; scoped KVM pending | Prior compiler refuses the void boundary; 56 shared host checks pass, including seven altered/incomplete/escaped-frame controls |

Recorded command/input/tool observations:

- `sc-native-void-20261012/host-before.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /tmp/tmpdelggc68/void-inline-source.bc -o /tmp/tmpdelggc68/void-inline-import.bc
- `sc-native-void-20261012/play_dead_common-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-void-20261012/original/1946.bc -o /workspaces/repository/.build/sc-native-void-20261012/play_dead_common/before.bc
- `sc-native-void-20261012/mwait_idle-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-void-20261012/original/1316.bc -o /workspaces/repository/.build/sc-native-void-20261012/mwait_idle/before.bc

Observed results (source statements, including failed attempts):

- `sc-native-void-20261012/guest-controller.log`: /play_dead_common.o FAIL rc=-13 stage=load executed=false
- `sc-native-void-20261012/guest-controller.log`: /_raw_spin_lock_irq.o FAIL rc=-2 stage=open executed=false
- `sc-native-void-20261012/guest-controller.log`: /_raw_read_lock_irq.o FAIL rc=-2 stage=open executed=false
- `sc-native-void-20261012/_raw_read_lock_irq-before.log.gz`: #8 0x0000719472372ae8 (anonymous namespace)::restoreNativeInlineFrames(llvm::Module&, ebpfos::ImageTypes&, ebpfos::native_set::List const&, unsigned int&) btf_type_pass.cpp:0:0
- `sc-native-void-20261012/_raw_read_lock_irq-before.log.gz`: #9 0x000071947236bf12 (anonymous namespace)::NativeSet::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `sc-native-void-20261012/_raw_read_lock_irq-before.log.gz`: #10 0x000071947236bd1c llvm::detail::PassModel<llvm::Module, (anonymous namespace)::NativeSet, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-void-20261012.001.csv](sc-native-void-20261012.001.csv).

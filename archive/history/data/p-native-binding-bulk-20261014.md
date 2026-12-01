# p-native-binding-bulk-20261014

Recorded 2026-10-10 from `results/p-native-binding-bulk-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-binding-bulk-20261014.md](../../../experiments/p-asm-files/native-binding-bulk-20261014.md):

> WK image `.build/p-native-binding-bulk-20261014/image`,
> SHA`3d0f16bc679a7ce29b19562d959989ff45d2de45d437d4ee0266747e3d82668b`;
> use unchanged `native-record-abi-20261014.def`, not the withdrawn marking.
> Capture includes all27 originals.
> The later split-record rule gains two compilations, admission WK pending.
> WK5,526 result:
> 0 newly admitted of1,012;93 own/78 closures unchanged. The former167 become
> 88 unresolved,74 earlier native-address stops and5 verifier failures;63 ABI
> stops remain. Registration has not cleared either class.
> Compressed raw `results/p-native-binding-bulk-20261014/` retains registry KVM,
> all prototype comparisons, census, compiler attempts and commands. Initial
> wrong-module IDs are withdrawn; all final44 names/IDs come from the consumed
> module's own inventory. Original machine objects stay linked in place;
> canonical IR/BTF/images are borrowed. Raw remains.

Recorded command/input/tool observations:

- `p-native-binding-bulk-20261014/lowered-retained/2755/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/w
- `p-native-binding-bulk-20261014/lowered-retained/19472/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/
- `p-native-binding-bulk-20261014/lowered-retained/11990/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/

Observed results (source statements, including failed attempts):

- `p-native-binding-bulk-20261014/retained-withdrawn-lower-before.log.gz`: {'arm': 'before', 'function': 'copy_oom_score_adj', 'compiled': False, 'stage': 'native-boundary', 'message': 'opt-18: /tmp/p-boundary-167-20261014/callers/2747.bc: error: Could not open input file: No such file or directory'}
- `p-native-binding-bulk-20261014/retained-withdrawn-lower-before.log.gz`: {'arm': 'before', 'function': 'kernel_clone', 'compiled': False, 'stage': 'native-boundary', 'message': 'opt-18: /tmp/p-boundary-167-20261014/callers/2752.bc: error: Could not open input file: No such file or directory'}
- `p-native-binding-bulk-20261014/registry.guest.json.gz`: elapsed_seconds=8.03521679341793
- `p-native-binding-bulk-20261014/groups.json.gz`: arch_lock_shadow_stack_status[0]=__x64_sys_prctl
- `p-native-binding-bulk-20261014/retained-groups.json.gz`: arch_lock_shadow_stack_status[0]=__x64_sys_prctl
- `p-native-binding-bulk-20261014/lowered-after/14605/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-boundary-167-20261014/lowered-after/14605/native.bc", "-o", "/tmp/p-boundary-167-20261014/low
- `p-native-binding-bulk-20261014/registry/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-binding-bulk-20261014/registry/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,258 regular files and read 754 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-binding-bulk-20261014.001.csv](p-native-binding-bulk-20261014.001.csv), [p-native-binding-bulk-20261014.002.csv](p-native-binding-bulk-20261014.002.csv), [p-native-binding-bulk-20261014.003.csv](p-native-binding-bulk-20261014.003.csv), [p-native-binding-bulk-20261014.004.csv](p-native-binding-bulk-20261014.004.csv), [p-native-binding-bulk-20261014.005.csv](p-native-binding-bulk-20261014.005.csv), [p-native-binding-bulk-20261014.006.csv](p-native-binding-bulk-20261014.006.csv), [p-native-binding-bulk-20261014.007.csv](p-native-binding-bulk-20261014.007.csv), [p-native-binding-bulk-20261014.008.csv](p-native-binding-bulk-20261014.008.csv), [p-native-binding-bulk-20261014.009.csv](p-native-binding-bulk-20261014.009.csv).

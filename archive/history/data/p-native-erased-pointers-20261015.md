# p-native-erased-pointers-20261015

Recorded 2026-10-10 from `results/p-native-erased-pointers-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-erased-pointers-20261015.md](../../../experiments/p-asm-files/native-erased-pointers-20261015.md):

> WK image `.build/p-native-binding-bulk-20261014/erased-pointers/image`; `native-erased-pointers-20261015.def`. V keeps caller/pointee typing; SC keeps indirect targets. Compressed raw: `results/p-native-erased-pointers-20261015/`. Adjacent callers, interfaces, counts, registrations.

Recorded command/input/tool observations:

- `p-native-erased-pointers-20261015/registry-and-erased-pointers/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-erased-pointers-20261015/machine-symbols.log.gz`: 00000000000006a8 d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `p-native-erased-pointers-20261015/machine-symbols.log.gz`: 00000000000000f0 d TRACE_SYSTEM____GFP_NOFAIL_BIT
- `p-native-erased-pointers-20261015/registry-and-erased-pointers.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2546881 (timeout)
- `p-native-erased-pointers-20261015/machine-symbols.log.gz`: 0000000000000790 d TRACE_SYSTEM_THERMAL_TRIP_PASSIVE
- `p-native-erased-pointers-20261015/lowered-after/14448/codegen.gz`: error: kernel-src/fs/binfmt_elf.c:1162:18: in function load_elf_binary i32 (ptr): 0x64efc9cd2bb0: i64 = GlobalAddress<ptr @elf_load> 0, kernel-src/fs/binfmt_elf.c:1162:18 too many arguments
- `p-native-erased-pointers-20261015/lowered-after/14448/codegen.gz`: error: kernel-src/fs/binfmt_elf.c:1188:11: in function load_elf_binary i32 (ptr): 0x64efc9d23810: i64 = GlobalAddress<ptr @elf_load> 0, kernel-src/fs/binfmt_elf.c:1188:11 too many arguments
- `p-native-erased-pointers-20261015/lowered-after/14448/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-erased-pointers-20261015/lowered-after/14448/native.bc", "-o", "/tmp/p-native-erased-p

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 151 regular files and read 110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-erased-pointers-20261015.001.csv](p-native-erased-pointers-20261015.001.csv).

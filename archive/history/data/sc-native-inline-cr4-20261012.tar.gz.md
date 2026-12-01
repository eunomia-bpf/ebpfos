# sc-native-inline-cr4-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-inline-cr4-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md):

> # Original inline CR4 boundaries
>
> Raw: `results/sc-native-inline-cr4-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | List-driven original inline retention and exact zero-argument scalar frame restoration | 0 credited separately; two read frames restored, all five original callers compile | 42 host groups: exact graph/type/checksum, no-op, idempotence, twelve altered/incomplete-frame refusals |
> | Register original CR4 read and pinning-preserving write; stock destructive permission | `__native_tlb_flush_global`, `__flush_tlb_all`, scoped KVM | Same helper object rejects on eleven-entry image and admits on thirteen-entry image; read/write controls admit, missing `CAP_SYS_BOOT` and ordinary imports reject |
> | Freeze original inline LLVM inputs in the runner/cache | 0 credited separately | Twelve runner tests; ten NativeSet stage comparisons and four protocol ELFs unchanged after final ABI guard |

Recorded command/input/tool observations:

- `sc-native-inline-cr4-20261012/cache_disable-pipeline-initial.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/sc-native-inline-cr4/cache_disable-idioms.bc", "-o", "/workspaces/repository/.build/sc-native-inline-cr4/cache_disable-assembly.bc"], "rc": -6, "seconds": 0.27334759943187237, "stdout": "", "stderr": "KOperation bindings: 212 matching image descriptors\nPer-CPU o
- `sc-native-inline-cr4-20261012/idempotence-before-after.log.gz`: "stderr": "function declaration may only have a unique !dbg attachment\nptr @native_frame\nLLVM ERROR: native-set produced invalid LLVM IR\nPLEASE submit a bug report to https://github.com/llvm/llvm-project/issues/ and include the crash backtrace.\nStack dump:\n0.\tProgram arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/cr4-idempotence-before.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-inline-cr4/host-debug/idempotence-original-import.bc -disable-output\n #0 0x00007cac2c1a73bf llvm::sy
- `sc-native-inline-cr4-20261012/cache_enable-pipeline-initial.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/sc-native-inline-cr4/cache_enable-idioms.bc", "-o", "/workspaces/repository/.build/sc-native-inline-cr4/cache_enable-assembly.bc"], "rc": -6, "seconds": 0.2858036579564214, "stdout": "", "stderr": "KOperation bindings: 212 matching image descriptors\nPer-CPU origi

Observed results (source statements, including failed attempts):

- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: /cr4_read.o PASS rc=0 stage=load executed=false
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: /cr4_write.o PASS rc=0 stage=load executed=false
- `sc-native-inline-cr4-20261012/compiler-source-snapshot.json.gz`: tools/componentizer/plan/x86_ir_pass.cpp=315f82fc49ffb7f41d81a1c89fa906c355c078d7cd5b92497d128d603b2b8075
- `sc-native-inline-cr4-20261012/compiler-source-snapshot.json.gz`: tools/componentizer/sections/pass.cpp=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `sc-native-inline-cr4-20261012/compiler-source-snapshot.json.gz`: tools/componentizer/static_calls/pass.cpp=11df8a8f8ea5e7c7b475f04dd0d235c8a279e5516794abca864ad77ec8584cba

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 99 regular files and read 73 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-native-inline-cr4-20261012/cache_disable-pipeline-final.log.gz: text exceeded the reader limit; its size is recorded in the CSV
- sc-native-inline-cr4-20261012/cache_enable-pipeline-final.log.gz: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [sc-native-inline-cr4-20261012.tar.gz.001.csv](sc-native-inline-cr4-20261012.tar.gz.001.csv), [sc-native-inline-cr4-20261012.tar.gz.002.csv](sc-native-inline-cr4-20261012.tar.gz.002.csv).

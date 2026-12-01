# p-native-physical-abi-20261014

Recorded 2026-10-10 from `results/p-native-physical-abi-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-physical-abi-20261014.md](../../../experiments/p-asm-files/native-physical-abi-20261014.md):

> WK handoff: `.build/p-native-physical-abi-20261014/image`, bzImage SHA
> `118ac3412be97f2180bfa7bfed2c840cb3145f7e40825994f88567319904241a`, with the definition above.
> The final owned KVM boot registers **1,549 IDs, return 0**, then reclaims the
> guest. Boundary availability stays **1,410 / 1,480**, 70 unavailable.
> No Linux entry differential or execution, verifier change, new KOperation or
> whole-image batch. Caller body admission is for WK.

Recorded command/input/tool observations:

- `p-native-physical-abi-20261014/13028-baseline.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-physical-abi-20261014/callers/13028.bc -o /tmp/p-native-physical-abi-20261014/13028-baseline.bc
- `p-native-physical-abi-20261014/13086-baseline.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-physical-abi-20261014/callers/13086.bc -o /tmp/p-native-physical-abi-20261014/13086-baseline.bc
- `p-native-physical-abi-20261014/10768-baseline.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-physical-abi-20261014/callers/10768.bc -o /tmp/p-native-physical-abi-20261014/10768-baseline.bc

Observed results (source statements, including failed attempts):

- `p-native-physical-abi-20261014/13028-baseline.log.gz`: LLVM ERROR: native-set __mutex_unlock_slowpath: source ABI differs from matching-image FUNC_PROTO
- `p-native-physical-abi-20261014/13086-baseline.log.gz`: LLVM ERROR: native-set __mutex_unlock_slowpath: source ABI differs from matching-image FUNC_PROTO
- `p-native-physical-abi-20261014/13028-baseline.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014/types.so -passes=ebpfos-native-set,verify /tmp/p-native-physical-abi-20261014/callers/13028.bc -o /tmp/p-native-physical-abi-20261014/13028-baseline.bc
- `p-native-physical-abi-20261014/13028-baseline.log.gz`: #8 0x0000778c8a5578c8 (anonymous namespace)::NativeSet::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) btf_type_pass.cpp:0:0
- `p-native-physical-abi-20261014/image-build-final/linux-final-link.log.gz`: removed VAR 24219 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549288 size=8 source_size=8 matches=0
- `p-native-physical-abi-20261014/image-build-final/linux-final-link.log.gz`: kept 60560 types; removed 578 invalid allocation descriptions
- `p-native-physical-abi-20261014/image-build-final/linux-zoffset-symbols.log.gz`: 00000000002d9740 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 800 regular files and read 332 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-physical-abi-20261014/scoped-artifacts/prepared-callers/functions-0.tsv.gz: scalar small_rows[8][2] too large for a key-data record
- p-native-physical-abi-20261014/scoped-artifacts/callers/functions-0.tsv.gz: scalar small_rows[8][2] too large for a key-data record

CSV extracts: [p-native-physical-abi-20261014.001.csv](p-native-physical-abi-20261014.001.csv).

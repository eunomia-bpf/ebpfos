# p-scheduler-native-forwarding-20261015

Recorded 2026-10-10 from `results/p-scheduler-native-forwarding-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p scheduler native forwarding 20261015. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-scheduler-native-forwarding-20261015/native-import-before-12.json.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/sched/types.so -passes=ebpfos-native-set,verify /tmp/p-scheduler-native-abi-20261015/before/12.bc -o /tmp/p-scheduler-native-abi-20261015/before/12/native.bc
- `p-scheduler-native-forwarding-20261015/native-import-before-6.json.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/sched/types.so -passes=ebpfos-native-set,verify /tmp/p-scheduler-native-abi-20261015/before/6.bc -o /tmp/p-scheduler-native-abi-20261015/before/6/native.bc
- `p-scheduler-native-forwarding-20261015/native-import-before-3.json.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/sched/types.so -passes=ebpfos-native-set,verify /tmp/p-scheduler-native-abi-20261015/before/3.bc -o /tmp/p-scheduler-native-abi-20261015/before/3/native.bc

Observed results (source statements, including failed attempts):

- `p-scheduler-native-forwarding-20261015/native-import-before-12.json.gz`: LLVM ERROR: native-set _printk_deferred: source ABI differs from matching-image FUNC_PROTO
- `p-scheduler-native-forwarding-20261015/select-consumers.json.gz`: "failed": 0,
- `p-scheduler-native-forwarding-20261015/native-import-before-12.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/sched/types.so", "-passes=ebpfos-native-set,verify", "/tmp/p-scheduler-native-abi-20261015/before/12.bc", "-o", "/tmp/p-scheduler-native-abi-20261015/before/12/native.bc"], "rc": -6, "function": "replenish_dl_entity"}
- `p-scheduler-native-forwarding-20261015/native-import-before-12.json.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/sched/types.so -passes=ebpfos-native-set,verify /tmp/p-scheduler-native-abi-20261015/before/12.bc -o /tmp/p-scheduler-native-abi-20261015/before/12/native.bc
- `p-scheduler-native-forwarding-20261015/lower-1/idioms.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/loop-counts.so", "-load-pass-plugin=/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/sections.so", "-load-pass-plugin=/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/clamp.so", "-load-pass-plugin=/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-scheduler-native-abi-20261015/after/1/native.bc", "-o", "/tmp/p-scheduler-native-abi-20261015/after/1/idioms.bc"], "rc": 0}
- `p-scheduler-native-forwarding-20261015/lower-1/kernel-globals.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/kernel-globals.so", "-passes=ebpfos-native-kernel-globals,verify", "/tmp/p-scheduler-native-abi-20261015/after/1/assembly.bc", "-o", "/tmp/p-scheduler-native-abi-20261015/after/1/kernel-globals.bc"], "rc": 1}
- `p-scheduler-native-forwarding-20261015/lower-1/kernel-globals.json.gz`: LLVM ERROR: Could not load library '/tmp/p-scheduler-native-abi-20261015/borrowed-compiler/kernel-globals.so': /tmp/p-scheduler-native-abi-20261015/borrowed-compiler/kernel-globals.so: cannot open shared object file: No such file or directory

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 251 regular files and read 245 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-scheduler-native-forwarding-20261015/native-import-before-12.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-before-18.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-after-23.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-before-1.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-after-7.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-after-6.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/native-import-before-15.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-scheduler-native-forwarding-20261015/select-consumers.json.gz: JSON parsing failed; preserved diagnostic lines only

142 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-scheduler-native-forwarding-20261015.001.csv](p-scheduler-native-forwarding-20261015.001.csv).

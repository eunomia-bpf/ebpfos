# sc-native-inline-cr4-20261012

Recorded 2026-10-10 from `results/sc-native-inline-cr4-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc native inline cr4 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-native-inline-cr4-20261012/__flush_tlb_all-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/sc-native-inline-cr4/__flush_tlb_all-idioms.bc", "-o", "/workspaces/repository/.build/sc-native-inline-cr4/__flush_tlb_all-assembly.bc"], "rc": -6, "seconds": 0.28639856074005365, "stdout": "", "stderr": "KOperation bindings: 212 matching image descriptors\nPer-C
- `sc-native-inline-cr4-20261012/cache_disable-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/sc-native-inline-cr4/cache_disable-idioms.bc", "-o", "/workspaces/repository/.build/sc-native-inline-cr4/cache_disable-assembly.bc"], "rc": -6, "seconds": 0.27334759943187237, "stdout": "", "stderr": "KOperation bindings: 212 matching image descriptors\nPer-CPU ori
- `sc-native-inline-cr4-20261012/cache_enable-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/sc-native-inline-cr4/cache_enable-idioms.bc", "-o", "/workspaces/repository/.build/sc-native-inline-cr4/cache_enable-assembly.bc"], "rc": -6, "seconds": 0.2858036579564214, "stdout": "", "stderr": "KOperation bindings: 212 matching image descriptors\nPer-CPU origina

Observed results (source statements, including failed attempts):

- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: /cr4_read.o PASS rc=0 stage=load executed=false
- `sc-native-inline-cr4-20261012/contracts.serial.log.gz`: /cr4_write.o PASS rc=0 stage=load executed=false
- `sc-native-inline-cr4-20261012/selection.json.gz`: selected[2].own_body_verdict=not_compiled
- `sc-native-inline-cr4-20261012/selection.json.gz`: selected[3].admitted=false
- `sc-native-inline-cr4-20261012/selection.json.gz`: selected[3].own_body_verdict=not_compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-inline-cr4-20261012.001.csv](sc-native-inline-cr4-20261012.001.csv).

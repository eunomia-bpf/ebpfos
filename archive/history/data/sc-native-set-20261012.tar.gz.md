# sc-native-set-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-set-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-SET-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-SET-20261012.md):

> Key data. Compressed raw:
> `results/sc-native-set-20261012/` (kernel build, exact inputs, host controls,
> five scoped KVM boots, objects, verifier logs and earlier failures). One console
> notice corrupted the first final export; exact notice removal recovers all
> 38 members with a valid gzip CRC. The corrected runner's fresh export also
> passes the full CRC/member check; both wire streams remain intact.
> WK's next fresh L1 preparation uses `--native-set --kernel-build
> .build/sc-native-set/image`; its libbpf archive is
> `.build/sc-native-set/image/tools/bpf/resolve_btfids/libbpf/libbpf.a` through
> `EBPFOS_LIBBPF_ARCHIVE`. The executable list currently registers the first six;
> the larger ranked/native-boundary selection remains separate pending work.

Recorded command/input/tool observations:

- `sc-native-set-20261012/prb-import-first.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-set/callers/5306.bc -o /workspaces/repository/.build/sc-native-set/prb-import.bc
- `sc-native-set-20261012/lapic-compile.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/sc-native-set/lapic-typed.bc -o /workspaces/repository/.build/sc-native-set/lapic.o
- `sc-native-set-20261012/timespec-pipeline.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/kop-bindings.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/sc-native-set/timespec-idioms.bc -o /workspaces/repository/.build/sc-native-set/timespec-assembly.bc

Observed results (source statements, including failed attempts):

- `sc-native-set-20261012/final.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EINVAL
- `sc-native-set-20261012/final.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EINVAL
- `sc-native-set-20261012/final.serial.log.gz`: /user_exact.o PASS rc=0 stage=load executed=false
- `sc-native-set-20261012/final.serial.log.gz`: /user_empty_null.o PASS rc=0 stage=load executed=false
- `sc-native-set-20261012/original-copy.serial.log.gz`: /original_romsignature.o PASS rc=0 stage=load executed=false
- `sc-native-set-20261012/original-copy.serial.log.gz`: NATIVE_CONTROL_FAILURES=1
- `sc-native-set-20261012/original-copy.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3093140 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 57 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-set-20261012.tar.gz.001.csv](sc-native-set-20261012.tar.gz.001.csv).

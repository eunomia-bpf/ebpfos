# sc-global-scalar-20261013

Recorded 2026-10-10 from `results/sc-global-scalar-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc global scalar 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-global-scalar-20261013/clang-18-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-global-scalar-20261013/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-global-scalar-20261013/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-global-scalar-20261013/contracts.serial.log.gz`: /global_scalar_zero.o PASS rc=0 stage=load executed=false
- `sc-global-scalar-20261013/contracts.serial.log.gz`: /global_scalar_last.o PASS rc=0 stage=load executed=false
- `sc-global-scalar-20261013/originals-new.identity.json.gz`: elapsed_seconds=8.54074792843312
- `sc-global-scalar-20261013/fixed-image/linux-final-link.log.gz`: Failed to generate BTF for vmlinux
- `sc-global-scalar-20261013/final-image/linux-zoffset-symbols.log.gz`: 00000000002bf2e0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 147 regular files and read 104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-global-scalar-20261013.001.csv](sc-global-scalar-20261013.001.csv).

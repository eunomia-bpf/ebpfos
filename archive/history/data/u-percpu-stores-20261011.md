# u-percpu-stores-20261011

Recorded 2026-10-10 from `results/u-percpu-stores-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u percpu stores 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-stores-20261011/diagnostics/compile-selected-binding-fixed.log.gz`: {'function': 'store_test', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in store_test'}
- `u-percpu-stores-20261011/diagnostics/kernel-build.log.gz`: /workspaces/repository/kernel/kernel/ebpfos/percpu_stores.c:116:20: error: use of undeclared identifier 'BPF_PROG_TYPE_EBPFOS_COMPONENT'
- `u-percpu-stores-20261011/diagnostics/kernel-build.log.gz`: make[5]: *** [/workspaces/repository/kernel/scripts/Makefile.build:289: kernel/ebpfos/percpu_stores.o] Error 1
- `u-percpu-stores-20261011/diagnostics/kernel-build-fixed.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `u-percpu-stores-20261011/diagnostics/kernel-build-fixed.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `u-percpu-stores-20261011/candidate/matrix.txt.gz`: libbpf: failed to find valid kernel BTF

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 77 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-stores-20261011.001.csv](u-percpu-stores-20261011.001.csv).

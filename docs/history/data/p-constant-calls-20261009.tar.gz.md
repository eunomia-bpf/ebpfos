# p-constant-calls-20261009.tar.gz

Recorded 2026-10-10 from `results/p-constant-calls-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 339,968 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p constant calls 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-constant-calls-20261009/batch-command.txt`: tar -xOf results/p-asm-files-20261007.tar.gz p-asm-files-20261007/image.elf | EBPFOS_TYPE_BTF=/workspaces/repository/.build/p-stream-image-20261009/vmlinux .build/p-constant-calls-20261009/batch /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc .build/wk-whole-kernel/20261009T200059Z/assembly-catalog.json /workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv - results/p-constant-calls-20261009/assembly.bc results/p-constant-calls-20261009/assembly-report.json --kop-bindings-plugin .build/wk-whole-kernel/20261009T200059Z/kop-bindings.so
- `p-constant-calls-20261009/identities.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-constant-calls-20261009/initial-merged-stack-codegen.log`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-constant-calls-20261009/family/lifted.bc -o /workspaces/repository/.build/p-constant-calls-20261009/family/closure.o

Observed results (source statements, including failed attempts):

- `p-constant-calls-20261009/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-constant-calls-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 111: type/data 1, fixup section .text offset 118=1
- `p-constant-calls-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 20: type/data 3, fixup section .text offset 192=2
- `p-constant-calls-20261009/previous-selected-report.json`: functions[1].status=unavailable
- `p-constant-calls-20261009.tar.gz:artifact-counts`: regular_files=67
- `p-constant-calls-20261009.tar.gz:artifact-counts`: member_bytes=1421090

The extract contains 7,787 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 67 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-constant-calls-20261009.tar.gz.001.csv](p-constant-calls-20261009.tar.gz.001.csv).

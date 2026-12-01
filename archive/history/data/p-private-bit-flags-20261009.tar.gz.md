# p-private-bit-flags-20261009.tar.gz

Recorded 2026-10-10 from `results/p-private-bit-flags-20261009.tar.gz`. Run date 2026-10-09 (name); workstream P; stored allocation 2,211,840 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p private bit flags 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-private-bit-flags-20261009/initial-family-command.log`: Traceback (most recent call last):
- `p-private-bit-flags-20261009/initial-family-command.log`: File "/workspaces/repository/archive/experiments/p-inline-asm/run-family.py", line 146, in <module>
- `p-private-bit-flags-20261009/initial-family-command.log`: command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'lifted.bc','-o',build/'closure.o'])

Observed results (source statements, including failed attempts):

- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].asm=.byte 0xf3,0x0f,0xa6,0xd0
- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].constraints=={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags}
- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].first_function=sha256_blocks_phe
- `p-private-bit-flags-20261009.tar.gz:artifact-counts`: regular_files=85
- `p-private-bit-flags-20261009.tar.gz:artifact-counts`: member_bytes=5786276
- `p-private-bit-flags-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The extract contains 62,075 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 69 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-private-bit-flags-20261009.tar.gz.001.csv](p-private-bit-flags-20261009.tar.gz.001.csv), [p-private-bit-flags-20261009.tar.gz.002.csv](p-private-bit-flags-20261009.tar.gz.002.csv), [p-private-bit-flags-20261009.tar.gz.003.csv](p-private-bit-flags-20261009.tar.gz.003.csv), [p-private-bit-flags-20261009.tar.gz.004.csv](p-private-bit-flags-20261009.tar.gz.004.csv), [p-private-bit-flags-20261009.tar.gz.005.csv](p-private-bit-flags-20261009.tar.gz.005.csv), [p-private-bit-flags-20261009.tar.gz.006.csv](p-private-bit-flags-20261009.tar.gz.006.csv), [p-private-bit-flags-20261009.tar.gz.007.csv](p-private-bit-flags-20261009.tar.gz.007.csv), [p-private-bit-flags-20261009.tar.gz.008.csv](p-private-bit-flags-20261009.tar.gz.008.csv).

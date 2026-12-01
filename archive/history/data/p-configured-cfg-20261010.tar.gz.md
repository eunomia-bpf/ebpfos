# p-configured-cfg-20261010.tar.gz

Recorded 2026-10-10 from `results/p-configured-cfg-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 937,984 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p configured cfg 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-configured-cfg-20261010/compiler-attempts/batch-build.log`: 0.	Program arguments: /usr/lib/llvm-18/bin/clang -cc1 -triple x86_64-pc-linux-gnu -emit-obj -dumpdir .build/p-atomic-registers-20261009/asm-files.so- -disable-free -clear-ast-before-backend -disable-llvm-verifier -discard-value-names -main-file-name asm_file_batch.cpp -mrelocation-model pic -pic-level 2 -fhalf-no-semantic-interposition -mframe-pointer=none -fmath-errno -ffp-contract=on -fno-rounding-math -mconstructor-aliases -funwind-tables=2 -target-cpu x86-64 -tune-cpu generic -debugger-tuning=gdb -fdebug-compilation-dir=/worksp
- `p-configured-cfg-20261010/compiler-attempts/batch-build.log`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-configured-cfg-20261010/family-initial-failure.log`: ValueError: --kop-bindings-plugin is required for configured-cfg
- `p-configured-cfg-20261010/family/assembly-report.json`: functions[0].abi_failure=
- `p-configured-cfg-20261010/family/admission-verifier.log`: processed 223 insns (limit 1000000) max_states_per_insn 1 total_states 17 peak_states 17 mark_read 0
- `p-configured-cfg-20261010/family/bpf-verifier.log`: processed 223 insns (limit 1000000) max_states_per_insn 1 total_states 17 peak_states 17 mark_read 0
- `p-configured-cfg-20261010.tar.gz:artifact-counts`: regular_files=145
- `p-configured-cfg-20261010.tar.gz:artifact-counts`: member_bytes=4267912
- `p-configured-cfg-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 145 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-configured-cfg-20261010.tar.gz.001.csv](p-configured-cfg-20261010.tar.gz.001.csv).

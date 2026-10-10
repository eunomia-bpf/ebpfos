# sc-hub-binding-effects-20261009.tar.gz

Recorded 2026-10-10 from `results/sc-hub-binding-effects-20261009.tar.gz`. Run date 2026-10-09 (name); lane SC; stored allocation 26,501,120 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc hub binding effects 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-hub-binding-effects-20261009/baseline-mixed-dependencies-failure-run.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/baseline.so -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/kop-bindings.so -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/asm-files.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,ebpfos-static-call-lower,ebpfos-indirect-lower,ebpfos-indirect-discovery,verify -disable-output /workspaces/canonical/20261006-2d3e88d9f/linked-ir.b
- `sc-hub-binding-effects-20261009/candidate-mixed-dependencies-failure-run.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/candidate.so -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/kop-bindings.so -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/asm-files.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,ebpfos-static-call-lower,ebpfos-indirect-lower,ebpfos-indirect-discovery,verify -disable-output /workspaces/canonical/20261006-2d3e88d9f/linked-ir
- `sc-hub-binding-effects-20261009/candidate-static_calls-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-hub-binding-effects-20261009/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-hub-binding-effects-20261009/candidate-static_calls-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-hub-binding-effects-20261009/baseline-assembly.json`: failure_clusters.REP MOVSB exception recovery requires its image descriptor=1
- `sc-hub-binding-effects-20261009/baseline-assembly.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `sc-hub-binding-effects-20261009/baseline-assembly.json`: failure_clusters.exception recovery required at offset 13: type/data 3, fixup section .text offset 192=4
- `sc-hub-binding-effects-20261009.tar.gz:artifact-counts`: member_bytes=374632352
- `sc-hub-binding-effects-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=7
- `sc-hub-binding-effects-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=43

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,837 regular files and read 286 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-hub-binding-effects-20261009/baseline-compiler/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-hub-binding-effects-20261009/baseline-compiler/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-hub-binding-effects-20261009/candidate-discovery.json: 150604624 bytes of text not read
- sc-hub-binding-effects-20261009/compiler/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-hub-binding-effects-20261009/compiler/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-hub-binding-effects-20261009.tar.gz.001.csv](sc-hub-binding-effects-20261009.tar.gz.001.csv), [sc-hub-binding-effects-20261009.tar.gz.002.csv](sc-hub-binding-effects-20261009.tar.gz.002.csv), [sc-hub-binding-effects-20261009.tar.gz.003.csv](sc-hub-binding-effects-20261009.tar.gz.003.csv), [sc-hub-binding-effects-20261009.tar.gz.004.csv](sc-hub-binding-effects-20261009.tar.gz.004.csv), [sc-hub-binding-effects-20261009.tar.gz.005.csv](sc-hub-binding-effects-20261009.tar.gz.005.csv), [sc-hub-binding-effects-20261009.tar.gz.006.csv](sc-hub-binding-effects-20261009.tar.gz.006.csv), [sc-hub-binding-effects-20261009.tar.gz.007.csv](sc-hub-binding-effects-20261009.tar.gz.007.csv), [sc-hub-binding-effects-20261009.tar.gz.008.csv](sc-hub-binding-effects-20261009.tar.gz.008.csv), [sc-hub-binding-effects-20261009.tar.gz.009.csv](sc-hub-binding-effects-20261009.tar.gz.009.csv), [sc-hub-binding-effects-20261009.tar.gz.010.csv](sc-hub-binding-effects-20261009.tar.gz.010.csv), [sc-hub-binding-effects-20261009.tar.gz.011.csv](sc-hub-binding-effects-20261009.tar.gz.011.csv), [sc-hub-binding-effects-20261009.tar.gz.012.csv](sc-hub-binding-effects-20261009.tar.gz.012.csv), [sc-hub-binding-effects-20261009.tar.gz.013.csv](sc-hub-binding-effects-20261009.tar.gz.013.csv).

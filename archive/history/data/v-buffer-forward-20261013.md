# v-buffer-forward-20261013

Recorded 2026-10-10 from `results/v-buffer-forward-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v buffer forward 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-buffer-forward-20261013/host/existing-host-source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-buffer-forward-20261013/host/existing-host-source-ir.log.gz`: !22 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-buffer-forward-20261013/host/existing-host-twice-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-buffer-forward-20261013/preparation-notes.txt.gz`: Initial terminal-only host failures: shared linking of the image's executable libbpf archive rejected R_X86_64_TPOFF32 against libbpf_errstr.buf; -lbpf then lacked a development alias. The working build uses -l:libbpf.so.1. A Python script beside types.so selected it as stdlib types (PyInit_types); python3 -P repaired lookup. KOperation binding first lacked EBPFOS_TYPE_BTF; rerun supplies the matching image. Premature -mtriple=bpf prevented the existing x86 DF proof; keeping the source triple until the instruction pass gives changed=1/unmapped=0. The retired WK linkage plugin caused a host FileNotFoundError; the coherent frozen sour
- `v-buffer-forward-20261013/differential.log.gz`: {"entry": "forward_copy", "paired_cases": 2048, "differences": 0, "distinct_results": 2039}
- `v-buffer-forward-20261013/identities.json.gz`: tools/componentizer/btf_type_pass.cpp=3414973d48a49eefe8c9f4e25fd1db8ea50b8b51caae4fcc81ecec64c61d7bb5
- `v-buffer-forward-20261013/scoped/8498-candidate-types.log.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-buffer-forward-20261013/differential-buffers/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=3 instructions=270
- `v-buffer-forward-20261013/differential-buffers/stock-verifier.log`: processed 838 insns (limit 1000000) max_states_per_insn 4 total_states 14 peak_states 11 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 167 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-buffer-forward-20261013/exact-caller-query.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-buffer-forward-20261013.001.csv](v-buffer-forward-20261013.001.csv).

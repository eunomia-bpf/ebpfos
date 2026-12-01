# p-df-extraction-20261012

Recorded 2026-10-10 from `results/p-df-extraction-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p df extraction 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-df-extraction-20261012/assembly-retired-input-failure.log`: 0.	Program arguments: opt-18 -load-pass-plugin=.build/p-trap-context/bindings.so -load-pass-plugin=.build/p-next-family/asm-files-final.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -o .build/p-next-family/assembly-final.bc

Observed results (source statements, including failed attempts):

- `p-df-extraction-20261012/scoped-controller.log`: {"function": "copy_siginfo_to_user", "id": "3250", "source_sha256": "f4b46b4fc9ddc867d693069492488c394c2b3c846f14b232ac506eaa55a7c891", "before": {"compiled": false, "stage": "codegen", "message": "LLVM ERROR: Named registers not implemented for this target", "direction_clear": 7, "direction_sites": 7}, "after": {"compiled": false, "stage": "codegen", "message": "LLVM ERROR: Named registers not implemented for this target", "direction_clear": 7, "direction_sites": 7}}
- `p-df-extraction-20261012/units-build.log`: .build/p-next-family/compiler/tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-df-extraction-20261012/protected-controller.log`: 7 protected CALL compiler controls passed; host only, no admission claim.
- `p-df-extraction-20261012/host/report.json`: functions[0].decode_failure=
- `p-df-extraction-20261012/host/report.json`: functions[0].failure=
- `p-df-extraction-20261012/host/report.json`: functions[0].status=lifted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 284 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-df-extraction-20261012/host-final/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host-callee-contract/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host-verified/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/protected-controls/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host/features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-df-extraction-20261012.001.csv](p-df-extraction-20261012.001.csv).

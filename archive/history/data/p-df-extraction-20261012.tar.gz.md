# p-df-extraction-20261012.tar.gz

Recorded 2026-10-10 from `results/p-df-extraction-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/df-extraction-20261012.md](../../../experiments/p-asm-files/df-extraction-20261012.md):

> Key CSV. Raw
> `results/p-df-extraction-20261012/`, retained as the same-name `.tar.gz` after
> publication. LLVM 18.1.3, native Linux 7.1.8 #10, fixture-free L1 #17;
> canonical inputs are read in place. Missing-summary and set-DF controls stay
> unknown; three extraction, eight source-ABI and seven CALL controls pass.
> The source C argument ABI remains separate from this conditional DF fact.

Recorded command/input/tool observations:

- `p-df-extraction-20261012/assembly-retired-input-failure.log`: 0.	Program arguments: opt-18 -load-pass-plugin=.build/p-trap-context/bindings.so -load-pass-plugin=.build/p-next-family/asm-files-final.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -o .build/p-next-family/assembly-final.bc

Observed results (source statements, including failed attempts):

- `p-df-extraction-20261012/assembly-report-draft.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-df-extraction-20261012/assembly-report-draft.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-df-extraction-20261012/assembly-report-draft.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-df-extraction-20261012/source-abi-controls.log`: PASS 8 extracted source ABI/DF controls; no KVM execution
- `p-df-extraction-20261012/units-build.log`: .build/p-next-family/compiler/tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-df-extraction-20261012/units-build.log`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 293 regular files and read 140 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-df-extraction-20261012/host/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host-callee-contract/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host-final/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/host-verified/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/key.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-df-extraction-20261012/protected-controls/features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-df-extraction-20261012.tar.gz.001.csv](p-df-extraction-20261012.tar.gz.001.csv).

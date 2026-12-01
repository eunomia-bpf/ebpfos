# p-trap-records-20261012.tar.gz

Recorded 2026-10-10 from `results/p-trap-records-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/trap-record-transport-20261012.md](../../../experiments/p-asm-files/trap-record-transport-20261012.md):

> Raw: `results/p-trap-records-20261012/`, compressed after publication as
> `results/p-trap-records-20261012.tar.gz`. No canonical assets copied; no owned
> guest survives. A current source recheck confirms six U/V/SC controllers still
> use raw `Popen` and leave guest init idling; the CSV names their committed
> sources. These remain the other workstreams' launcher gaps identified by the
> shared guest audit.

Recorded command/input/tool observations:

- `p-trap-records-20261012/load-only/fixture-free-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct 12 05:50:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-trap-records-20261012/extraction-final/after/file-report.json`: functions[0].failure=
- `p-trap-records-20261012/extraction-final/before/file-report.json`: functions[0].failure=
- `p-trap-records-20261012/compiler-source-manifest.json`: tools/ownership/ir_pass.cpp=89ef16b1e86d4df227342579a69b71468108a2b46b26743027d42a3ebdee1518
- `p-trap-records-20261012/compiler-source-manifest.json`: tools/componentizer/btf_container_pass.cpp=d89aa991b5f1c92e4594beeeaa658323c4985fefb2f6e11fb7ba966e4006cd26
- `p-trap-records-20261012/compiler-source-manifest.json`: tools/componentizer/btf_type_pass.cpp=e285055fb8ac71eedbcc3f179752e56cc964ed80160871300424491891fdde9a
- `p-trap-records-20261012/wk-compiler-checkpoint.json.gz`: compiler_failure_causes[50].functions=1
- `p-trap-records-20261012/wk-compiler-checkpoint.json.gz`: compiler_failure_causes[50].owner=P
- `p-trap-records-20261012/wk-compiler-checkpoint.json.gz`: operations.build/loop-counts.so_reused=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 368 regular files and read 207 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-trap-records-20261012/extraction/after/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction/before/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-final/after/file-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-final/after/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-final/before/file-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-final/before/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-verified/after/file-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-trap-records-20261012/extraction-verified/after/objects.tsv: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-trap-records-20261012.tar.gz.001.csv](p-trap-records-20261012.tar.gz.001.csv).

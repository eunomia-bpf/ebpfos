# p-segment-read-20261011.tar.gz

Recorded 2026-10-10 from `results/p-segment-read-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p segment read 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-segment-read-20261011/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-segment-read-20261011/assembly-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-segment-read-20261011/assembly-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-segment-read-20261011/scoped-check.log`: KeyError: 'admitted'
- `p-segment-read-20261011/scoped-recovery.json`: reason=aggregate reporting accessed admitted on unmeasured graph rows after the completed load
- `p-segment-read-20261011/scoped-recovery.log`: {'id': 20944, 'function': 'get_segment_selector', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'instructions': 43, 'admitted': True, 'verification': 'admitted', 'verifier_class': None, 'verifier_message': '', 'rc': 0, 'errno': 22, 'stage': 'load', 'load_instructions': 51, 'global_functions': 3, 'global_root_verified': True, 'stock_verifier_attempted': True, 'verifier_instruction': None, 'load_verification': 'admitted', 'load_verifier_message': '', 'load_verifier_instruction': None, 'load_verifier_class': None, 'subprogram_verdicts': [{'function': 'get_segment_selector', 'raw_function': '__wk_btf_6765745f73

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 965 regular files and read 169 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-segment-read-20261011/compiler-source/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-segment-read-20261011/compiler-source/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-segment-read-20261011.tar.gz.001.csv](p-segment-read-20261011.tar.gz.001.csv), [p-segment-read-20261011.tar.gz.002.csv](p-segment-read-20261011.tar.gz.002.csv), [p-segment-read-20261011.tar.gz.003.csv](p-segment-read-20261011.tar.gz.003.csv).

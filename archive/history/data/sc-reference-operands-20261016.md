# sc-reference-operands-20261016

Recorded 2026-10-10 from `results/sc-reference-operands-20261016`. Run date 2026-10-16 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016.md](../../archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016.md):

> Operands,getter decisions,counts,identities. Raw `results/sc-reference-operands-20261016/` retains compressed receipts and frozen diagnostics,including setup failures and the interrupted first reader. LLVM/Clang18.1.3;canonical inputs borrowed. Backend controls retain kernel-style local symbol linkage;the initial preemptable declaration also refused and is preserved. WK admission/closure remains pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-reference-operands-20261016/imports.json.gz`: references[3].native_mismatch_bytes=160
- `sc-reference-operands-20261016/imports.json.gz`: references[3].native_mismatch_type=file
- `sc-reference-operands-20261016/imports.json.gz`: references[0].status=typed_function_reference
- `sc-reference-operands-20261016/imports.json.gz`: references[1].status=typed_function_reference
- `sc-reference-operands-20261016/imports.json.gz`: references[2].status=typed_function_reference
- `sc-reference-operands-20261016/publication.json.gz`: staged.archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016-counts.csv.mode=100644
- `sc-reference-operands-20261016/publication.json.gz`: staged.archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016-counts.csv.oid=70dc17271c4c380859c9a4163728c8839f475142
- `sc-reference-operands-20261016/publication.json.gz`: staged.archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016-counts.csv.sha256=57ca4962543b0e8081551a82795ccb366b845203723041a5171527fea760a10e

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 44 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-reference-operands-20261016/reader-final.json.gz: scalar stdout too large for a key-data record

CSV extracts: [sc-reference-operands-20261016.001.csv](sc-reference-operands-20261016.001.csv).

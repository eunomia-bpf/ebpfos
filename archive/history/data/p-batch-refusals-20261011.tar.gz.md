# p-batch-refusals-20261011.tar.gz

Recorded 2026-10-10 from `results/p-batch-refusals-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Batch-refusal CSV cites
> `results/p-batch-refusals-20261011.tar.gz`
> (expanded `results/p-batch-refusals-20261011/`). LLVM 18.1.3; paired MC-only
> runs over all 120 extents, with canonical inputs referenced in place.

Recorded command/input/tool observations:

- `p-batch-refusals-20261011/toolchain.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-batch-refusals-20261011/baseline-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-batch-refusals-20261011/baseline-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-batch-refusals-20261011/baseline-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-batch-refusals-20261011/candidate-report.json`: functions[119].failure=no observed caller ABI
- `p-batch-refusals-20261011/candidate-report.json`: functions[119].status=unavailable
- `p-batch-refusals-20261011/inline-tests.log`: test_encoded_instructions_keep_the_decoded_failure (__main__.McRefusal.test_encoded_instructions_keep_the_decoded_failure) ... ok

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-batch-refusals-20261011.tar.gz.001.csv](p-batch-refusals-20261011.tar.gz.001.csv).

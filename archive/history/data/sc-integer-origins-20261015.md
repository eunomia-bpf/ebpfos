# sc-integer-origins-20261015

Recorded 2026-10-10 from `results/sc-integer-origins-20261015`. Run date 2026-10-15 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/EXPOSED-CPU-SOURCES-20261015.md](../../archive/experiments/sc-static-calls/EXPOSED-CPU-SOURCES-20261015.md):

> LLVM18.1.3; compiler base `93ddf4f88`; borrowed prepared IR `13a742eafa9b`,
> matching descriptor `97a92b81cc8b`; no input copied. Compressed raw:
> `results/sc-integer-origins-20261015/evidence.tar.gz`. Initial fixture-builder
> failure and unavailable ASan runtime are retained separately from passing checks.
> WK's latest checkpoint is807/1,012 compiled (+103/0 losses), with admission and
> closure pending; the preceding completed scope remains91 admitted /78 closed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-integer-origins-20261015/parent-publication.json.gz`: content_sha256.tools/componentizer/static_calls/pass.cpp=f67c8f15efea8ef6ebe27077756b3090481c44fe99b8aad84bd0bff7e8cad172

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-integer-origins-20261015.001.csv](sc-integer-origins-20261015.001.csv).

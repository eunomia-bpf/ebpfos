# sc-stack-storage-20261015

Recorded 2026-10-10 from `results/sc-stack-storage-20261015`. Run date 2026-10-15 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STACK-POINTER-STORAGE-20261015.md](../../archive/experiments/sc-static-calls/STACK-POINTER-STORAGE-20261015.md):

> Baseline fails the new positive; candidate passes15 new controls and the full
> object-type suite. All464 bodies verify;2,820 pointer identities,199 indirect
> field sets and source operands remain identical.
> Complete group, stack descriptions and controls.
> Compiler base63b79539b, LLVM18.1.3; prepared4ba598f642f2,
> descriptor7ce3db9fac9d. WK remains704 compiled /91 admitted /78 closed;
> acceptance pending. Raw: `results/sc-stack-storage-20261015/evidence.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-stack-storage-20261015/parent-publication.json.gz`: content_sha256.tools/componentizer/static_calls/pass.cpp=d88b363a8a8f7202b6cf0105a17153af2f0b345f239b098465e900a8a277d769

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-stack-storage-20261015.001.csv](sc-stack-storage-20261015.001.csv).

# v-container-readers-20261013

Recorded 2026-10-10 from `results/v-container-readers-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-READERS-20261013.md](../../../experiments/v-verifier/CONTAINER-READERS-20261013.md):

> The shared record/byte family adds an embedded-root reader with an independent
> scalar output. Eight globals verify at 574 processed instructions; baseline
> rejects its caller at 67, with zero BPF executions. Native Linux runs separately.
> LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; unchanged limits.
> Initial x86-target source diagnostics skipped BPF readers; corrected scoped inputs
> select BPF and remove unrelated image assembler labels, with no original KVM load.
> CSV cites compressed raw
> `results/v-container-readers-20261013/raw.tar.gz`. No whole-image run was launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-readers-20261013/validation.json.gz`: baseline_failure=arg#0 requires BTF object offset 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-readers-20261013.001.csv](v-container-readers-20261013.001.csv).

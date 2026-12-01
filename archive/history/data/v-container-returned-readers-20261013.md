# v-container-returned-readers-20261013

Recorded 2026-10-10 from `results/v-container-returned-readers-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-RETURNED-READERS-20261013.md](../../../experiments/v-verifier/CONTAINER-RETURNED-READERS-20261013.md):

> Generic container controls and the address-ABI suite pass, including changed-body,
> write/escape, unknown-call and narrow-roundtrip refusals; both older family modes
> keep their instructions. Ten globals verify at 614 processed instructions;
> baseline rejects at 81, zero BPF executions. A diagnostic missing the production
> pointer-result ABI first rejects at 84; corrected staging preserves that failure.
> The initial `word *` pointer-slot alias was source-invalid; its matching pairs
> are diagnostics only. The corrected native control loads `struct rb_node *` slots.
> LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; unchanged limits.
> CSV cites compressed raw
> `results/v-container-returned-readers-20261013/{raw,corrected}.tar.gz`. No full run or original
> load loop was launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-returned-readers-20261013/corrected-validation.json.gz`: baseline_failure=arg#0 requires BTF object offset 0
- `v-container-returned-readers-20261013/validation.json.gz`: baseline_failure=arg#0 requires BTF object offset 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-returned-readers-20261013.001.csv](v-container-returned-readers-20261013.001.csv).

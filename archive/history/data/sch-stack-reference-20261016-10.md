# sch-stack-reference-20261016-10

Recorded 2026-10-10 from `results/sch-stack-reference-20261016-10`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/late-cpu-nulls-20261016/analysis.md](../../archive/experiments/sch-file-link/late-cpu-nulls-20261016/analysis.md):

> All six verdicts, object hashes and raw messages. **Zero complete graph admissions, zero new links, zero entry-eligible arrivals.** RT has no newly verified graph to install from this rule. Fourteen actual loader attempts include eight full-log ENOSPC retries; those retries are capture attempts, not extra functions or admissions. Every receipt. Raw `results/sch-stack-reference-20261016-10/kvm-paired/` contains the serial stream, original completed loader records and full verifier logs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sch-stack-reference-20261016-10/controls-final.log`: LLVM ERROR: BTF and LLVM pointer storage sizes differ
- `sch-stack-reference-20261016-10/storage-controls.log`: 13 array storage controls passed

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 108 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sch-stack-reference-20261016-10.001.csv](sch-stack-reference-20261016-10.001.csv).

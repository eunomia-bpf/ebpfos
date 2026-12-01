# v-sched-object-order-20261015.tar.gz

Recorded 2026-10-10 from `results/v-sched-object-order-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SCHEDULER-OBJECT-ORDER-20261015.md](../../../experiments/v-verifier/SCHEDULER-OBJECT-ORDER-20261015.md):

> Compiler source `8832b240a` plus the isolated three-line change; borrowed U typed-global image and six saved scheduler inputs from its storage-class diagnostic. These inputs use U's per-root native boundary: this is **host PoC evidence, not scheduler module-cut admission or execution**. WK alone measures the full scheduler cut. Raw: `results/v-sched-object-order-20261015/host-results.json.gz` and hash-checked `checks.tar.gz`, including frozen sources, commands, inputs, paired plugins, outputs and withdrawn drafts. No KVM was launched, and no cycle or differential result is claimed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-sched-object-order-20261015/host-results.json.gz`: rows[0].admitted=unmeasured
- `v-sched-object-order-20261015/host-results.json.gz`: rows[1].admitted=unmeasured
- `v-sched-object-order-20261015/host-results.json.gz`: rows[2].admitted=unmeasured
- `v-sched-object-order-20261015/host-results.json.gz`: rows[3].admitted=unmeasured
- `v-sched-object-order-20261015/host-results.json.gz`: rows[4].admitted=unmeasured
- `v-sched-object-order-20261015/host-results.json.gz`: rows[5].admitted=unmeasured

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-sched-object-order-20261015.tar.gz.001.csv](v-sched-object-order-20261015.tar.gz.001.csv).

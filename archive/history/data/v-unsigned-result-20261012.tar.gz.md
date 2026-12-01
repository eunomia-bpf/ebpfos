# v-unsigned-result-20261012.tar.gz

Recorded 2026-10-10 from `results/v-unsigned-result-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md](../../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md):

> # Unsigned copy count results
>
> Raw: `results/v-unsigned-result-20261012/`; key CSV. No kernel change or budget change.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | All-return unsigned count bound, transported from the actual compiled callee to its exact buffer suffix | WK scoped +0; containing full-run acceptance pending | 8,192/8,192 separate-native copy/suffix pairs; copy and count-helper globals independently checked |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-unsigned-result-20261012/wk-scoped-controller.log.gz`: hub scoped result {"scope_names": ["_copy_from_user", "copy_from_kernel_nofault"], "revision": "4ed6fa97cd67de1ea5c2f1392f2404b366b49f44", "parent": "results/wk-20261012T082200Z", "rows": [{"function": "_copy_from_user", "compiled": true, "own_body_verdict": "rejected", "reason": "other: # type=scalar expected=fp", "owner": "P", "measurement": {"id": 15345, "function": "_copy_from_user", "compiled": true, "compiler_stage": "compiled", "compiler_message": "", "instructions": 35, "admitted": false, "verification": "verifier_failure", "shared_state_external": true, "input_ir_hash": "53b2e2eb3a3915fcf6b9b69ecc35371cd82dc20b6a6d001bb3e33
- `v-unsigned-result-20261012/shared-index-check.json.gz`: failed_check=incorrectly expected the entire shared index to contain only V paths; shell continued after assertion
- `v-unsigned-result-20261012/wk-scoped-controller.log.gz`: stock verdict cache: 0 reused; 5 need KVM
- `v-unsigned-result-20261012/wk-scoped-controller.log.gz`: KVM batch complete; admitted 2
- `v-unsigned-result-20261012/wk-scoped-readback.json.gz`: comparison.current.own_body_admitted=0
- `v-unsigned-result-20261012/wk-scoped-readback.json.gz`: comparison.delta.own_body_admitted=0
- `v-unsigned-result-20261012/wk-scoped-readback.json.gz`: comparison.previous.own_body_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-unsigned-result-20261012.tar.gz.001.csv](v-unsigned-result-20261012.tar.gz.001.csv).

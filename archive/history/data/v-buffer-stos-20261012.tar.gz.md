# v-buffer-stos-20261012.tar.gz

Recorded 2026-10-10 from `results/v-buffer-stos-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BUFFER-SUFFIX-20261012.md](../../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md):

> # Checked buffer suffix instruction
>
> Raw: `results/v-buffer-stos-20261012/`; key CSV. Kernel `e9fd2250c` adds one REP STOSB consumer; verifier analyses and budgets remain unchanged.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Original base/count with a scalar instruction window; only proved unsigned suffixes select it | WK scoped hubs +0; full-run acceptance pending | 8,192/8,192 copy/suffix pairs match separate native Linux; 1,432 distinct results |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-buffer-stos-20261012/wk-scoped-controller.log.gz`: hub scoped result {"scope_names": ["_copy_from_user", "copy_from_kernel_nofault"], "revision": "f7b211e648a89058110b702bb01a2d7bd5f5f75b", "parent": "results/wk-20261012T082200Z", "rows": [{"function": "_copy_from_user", "compiled": true, "own_body_verdict": "rejected", "reason": "pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first", "owner": "P", "measurement": {"id": 15345, "function": "_copy_from_user", "compiled": true, "compiler_stage": "compiled", "compiler_message": "", "instructions": 37, "admitted": false, "verification": "verifier_failure", "shared_state_external": true, "input_ir_hash":
- `v-buffer-stos-20261012/wk-scoped-controller.log.gz`: ImportError: cannot import name 'retire_published_payload' from 'retention' (/workspaces/repository/.build/wk-hub-checks/20261012T100549790333Z/sources/f7b211e648a89058110b702bb01a2d7bd5f5f75b/tools/eval/whole_image/retention.py)
- `v-buffer-stos-20261012/wk-scoped-controller.log.gz`: stock verdict cache: 0 reused; 5 need KVM
- `v-buffer-stos-20261012/wk-scoped-controller.log.gz`: KVM batch complete; admitted 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-buffer-stos-20261012.tar.gz.001.csv](v-buffer-stos-20261012.tar.gz.001.csv).

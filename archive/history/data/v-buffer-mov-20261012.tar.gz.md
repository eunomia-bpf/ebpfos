# v-buffer-mov-20261012.tar.gz

Recorded 2026-10-10 from `results/v-buffer-mov-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BUFFER-MOV-20261012.md](../../../experiments/v-verifier/BUFFER-MOV-20261012.md):

> # Fixed-width buffer windows
>
> Raw: `results/v-buffer-mov-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Proved cursor/count conservation; checked single MOV windows retaining load width, fault status and seed | WK first scope +0; nofault compilation regressed | 16,384/16,384 separate-native pairs: both seed modes, four widths, overlap, misalignment and zero-length NULL |
> | Retain bound instruction ID/payload through LLVM call merging | WK compilation restored; admission +0; full acceptance pending | Fresh 8,192/8,192 separate-native pairs; merged-store counterexample passes |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-buffer-mov-20261012/wk-scoped-first.json.gz`: named_subprograms[2].verdict=rejected
- `v-buffer-mov-20261012/wk-scoped-first.json.gz`: named_subprograms[3].verdict=rejected
- `v-buffer-mov-20261012/differential2/stock-verifier.log.gz`: processed 1631 insns (limit 1000000) max_states_per_insn 5 total_states 54 peak_states 45 mark_read 0
- `v-buffer-mov-20261012/differential2/bpf-kvm.log.gz`: ADMITTED btf=13 functions=2 globals=2 instructions=421
- `v-buffer-mov-20261012/wk-scoped-first.json.gz`: admitted=2
- `v-buffer-mov-20261012/wk-scoped-first-controller.log.gz`: stock verdict cache: 0 reused; 4 need KVM
- `v-buffer-mov-20261012/wk-scoped-first-controller.log.gz`: KVM batch complete; admitted 2
- `v-buffer-mov-20261012/wk-scoped-first-controller.log.gz`: hub scoped result {"scope_names": ["_copy_from_user", "copy_from_kernel_nofault"], "revision": "713a9ebf083da4d1112abf6e84317fdd733153c1", "parent": "results/wk-20261012T115821Z", "rows": [{"function": "_copy_from_user", "compiled": true, "own_body_verdict": "rejected", "reason": "other: # type=scalar expected=fp", "owner": "P", "measurement": {"id": 15345, "function": "_copy_from_user", "compiled": true, "compiler_stage": "compiled", "compiler_message": "", "instructions": 35, "admitted": false, "verification": "verifier_failure", "shared_state_external": true, "input_ir_hash": "afd41226a7116c76e1711d50241e2ea4620c7310023b01de3ab02

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-buffer-mov-20261012.tar.gz.001.csv](v-buffer-mov-20261012.tar.gz.001.csv).

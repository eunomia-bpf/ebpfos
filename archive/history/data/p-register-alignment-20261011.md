# p-register-alignment-20261011

Recorded 2026-10-10 from `results/p-register-alignment-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p register alignment 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-register-alignment-20261011/family-unprotected-orchestration.log`: elif 'ASM_RC=0' not in text:raise RuntimeError(f'{mode} failed: {path}')
- `p-register-alignment-20261011/family-unprotected-orchestration.log`: RuntimeError: bpf failed: /workspaces/repository/results/p-register-alignment-20261011/family-unprotected/bpf-kvm.log
- `p-register-alignment-20261011/scoped.log`: {'arm': 'before', 'function': 'rep_movs_alternative', 'compiled': False, 'stage': 'codegen', 'message': 'error: /workspaces/repository/kernel/arch/x86/lib/copy_user_64.S:36:0: in function rep_movs_alternative { i64, ptr, ptr } (i64, ptr, ptr): aggregate returns are not supported', 'instructions': None}
- `p-register-alignment-20261011/family-bounded/native-symbols.log`: 000000000028d2e0 0000000000000014 T __stack_chk_fail
- `p-register-alignment-20261011/family-bounded/native-symbols.log`: 000000000028d2e0 0000000000000014 T __stack_chk_fail_local
- `p-register-alignment-20261011/family-bounded/native-symbols.log`: 0000000000299850 000000000000001a t add_to_global_resize_failure.isra.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 240 regular files and read 149 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-register-alignment-20261011/scoped.log: text exceeded the reader limit; its size is recorded in the CSV
- p-register-alignment-20261011/all-120-summary.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-register-alignment-20261011.001.csv](p-register-alignment-20261011.001.csv).

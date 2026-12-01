# p-register-alignment-20261011.tar.gz

Recorded 2026-10-10 from `results/p-register-alignment-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/register-alignment-20261011.md](../../../experiments/p-asm-files/register-alignment-20261011.md):

> Counts, all 120 extents,
> scoped verdicts, paired cases
> and failed controls cite
> `results/p-register-alignment-20261011/`, compressed to
> `results/p-register-alignment-20261011.tar.gz`. LLVM 18.1.3; the scoped compiler
> uses WK `111520Z`'s saved pipeline. Canonical stock admission/native image:
> Linux 7.1.8 #10; execution/scoped-load image: retained locked-XOR Linux 7.1.8 #2.
> Limits unchanged.

Recorded command/input/tool observations:

- `p-register-alignment-20261011/compiler-identity.log`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-register-alignment-20261011/family-unprotected-orchestration.log`: elif 'ASM_RC=0' not in text:raise RuntimeError(f'{mode} failed: {path}')
- `p-register-alignment-20261011/family-unprotected-orchestration.log`: RuntimeError: bpf failed: /workspaces/repository/results/p-register-alignment-20261011/family-unprotected/bpf-kvm.log
- `p-register-alignment-20261011/shared-status.log`: M tools/componentizer/plan/asm_register_results.h
- `p-register-alignment-20261011/family-bounded/native-symbols.log`: 000000000028d2e0 0000000000000014 T __stack_chk_fail_local
- `p-register-alignment-20261011/family-bounded/native-symbols.log`: 0000000000299850 000000000000001a t add_to_global_resize_failure.isra.0
- `p-register-alignment-20261011/pipeline-identity.json`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,276 regular files and read 199 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-register-alignment-20261011/scoped.log: text exceeded the reader limit; its size is recorded in the CSV
- p-register-alignment-20261011/compiler-snapshot/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-alignment-20261011/compiler-snapshot/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-alignment-20261011/all-120-summary.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-register-alignment-20261011.tar.gz.001.csv](p-register-alignment-20261011.tar.gz.001.csv), [p-register-alignment-20261011.tar.gz.002.csv](p-register-alignment-20261011.tar.gz.002.csv), [p-register-alignment-20261011.tar.gz.003.csv](p-register-alignment-20261011.tar.gz.003.csv).

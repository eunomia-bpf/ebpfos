# u-image-nonnull-20261012.tar.gz

Recorded 2026-10-10 from `results/u-image-nonnull-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/construction-calls-20261012.md](../../archive/experiments/u-imports/construction-calls-20261012.md):

> Raw: `results/u-image-nonnull-20261012/construction-*`, compressed source hashes,
> build/test commands, product/core rows and fresh serial/output archives. The
> first build's missing libbpf include is retained separately. Guest commands
> record exact image identities; the CSV extracts counts and verdicts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-image-nonnull-20261012/kernel.log.gz`: /workspaces/repository/.build/u-image-nonnull/source/kernel/bpf/verifier.c:10359:15: error: no member named 'off' in 'struct bpf_reg_state'
- `u-image-nonnull-20261012/kernel-fixed.log.gz`: sta  t301ic |  #_de_failnew _a_yasc_qinliunei rcelas(ss._.##_.)n         a_m_ea#c#_quti recs_lcatsxs__lo#c#_kn(a_me#_#_VcAo_AnRstrGuSc__to)r
- `u-image-nonnull-20261012/physical-call-closed-hubs.csv.gz`: outcomes[0].reason=unproved-caller
- `u-image-nonnull-20261012/physical-call-closed-hubs.csv.gz`: outcomes[1].reason=all-callers-nonnull
- `u-image-nonnull-20261012/physical-call-closed-hubs.csv.gz`: outcomes[2].reason=unproved-caller
- `u-image-nonnull-20261012/construction-field-build.failed-include.log.gz`: 1 error generated.
- `u-image-nonnull-20261012/assembly-closed-final.log.gz`: ASSEMBLY	templates=537	failed_templates=0	unresolved_transfers=1	references=11206	module_failed=0	module_diagnostics=0	open_exported_scope=1
- `u-image-nonnull-20261012/assembly-closed-final.log.gz`: SUMMARY	functions=21482	pointer_arguments=29820	inferred=813	rounds=11	complete_image=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 142 regular files and read 111 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-image-nonnull-20261012/construction-host.csv.gz: some rows disagree with the table header; the CSV records the extent
- u-image-nonnull-20261012/construction-host.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-image-nonnull-20261012/contract-host.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-image-nonnull-20261012/construction-runtime-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-image-nonnull-20261012/interrupted-slot-inventory-canonical.tsv.gz: some rows disagree with the table header; the CSV records the extent
- u-image-nonnull-20261012/construction-host.before-footprint-review.csv.gz: some rows disagree with the table header; the CSV records the extent
- u-image-nonnull-20261012/construction-host.before-footprint-review.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-image-nonnull-20261012/global-cell-host.csv.gz: some rows disagree with the table header; the CSV records the extent

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-image-nonnull-20261012.tar.gz.001.csv](u-image-nonnull-20261012.tar.gz.001.csv).

# u-global-pointer-cells-20261012.tar.gz

Recorded 2026-10-10 from `results/u-global-pointer-cells-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/global-pointer-cells-20261012.md](../../archive/experiments/u-imports/global-pointer-cells-20261012.md):

> Raw: `results/u-global-pointer-cells-20261012/`; source inventory/BTF and host
> controls in `results/u-image-nonnull-20261012/prb-global-*` and
> `global-cell-host*`; priority source queries in
> `results/u-zone-nonnull-source-20261012/`. All outputs are compressed.
> **56 cell controls and nine integrated argument controls** pass without changing
> printed input IR. Recollecting after a new NULL writer removes both load facts
> and the prior inferred argument contract. The positive
> fixture has one proved load and one generated checked non-null formal. A fresh
> four-CPU KVM run admits its independent reader at **36 processed instructions**;
> all **2,048 checked source verdicts** and both input words match separate native
> Linux. The source compares the full 64-bit reader result with its expected
> arithmetic value and returns failure on a difference; the driver records the
> observed return and unchanged guard. Both stored object choices execute.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-global-pointer-cells-20261012/canonical-explanation.log.gz`: ASSEMBLY	templates=537	failed_templates=0	unresolved_transfers=1	references=11206	raw_code_templates=8	module_code_bytes=1	module_failed=0	module_diagnostics=0	open_exported_scope=1
- `u-global-pointer-cells-20261012/core-preparation.log.gz`: ADDRESS_READ_COPIES trace_event_raw_event_bpf_xdp_link_attach_failed copies=1
- `u-global-pointer-cells-20261012/canonical-explanation.log.gz`: SUMMARY	functions=21482	pointer_arguments=29820	inferred=813	rounds=11	complete_image=1
- `u-global-pointer-cells-20261012/core-preparation.log.gz`: IMPLICIT_INTEGER_RESULT_ABI functions=0
- `u-global-pointer-cells-20261012/core-preparation.log.gz`: ADDRESS_READ_ABI perf_trace_bpf_xdp_link_attach_failed arguments=1
- `u-global-pointer-cells-20261012/core-preparation.log.gz`: ADDRESS_READ_COPIES __dev_probe_failed copies=1
- `u-global-pointer-cells-20261012/core-preparation.log.gz`: ADDRESS_READ_ABI __dev_probe_failed arguments=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-global-pointer-cells-20261012/canonical-cells.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-global-pointer-cells-20261012.tar.gz.001.csv](u-global-pointer-cells-20261012.tar.gz.001.csv).

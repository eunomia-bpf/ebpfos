# u-address-equality-20261012.tar.gz

Recorded 2026-10-10 from `results/u-address-equality-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/address-equality-20261012.md](../../archive/experiments/u-imports/address-equality-20261012.md):

> Only a dominating equality edge supplies this fact. Opposite and non-dominating
> edges, variable offsets, one-past/outside addresses, overflow, weak roots and
> integer pointer reconstruction refuse. Source instructions and branch behavior
> are unchanged. LLVM optimization attributes and dereferences supply no proof.
> Neither a containing object nor a non-null address establishes a loaded field's
> publication phase, pointee type or write authority.
>
> Raw: `results/u-address-equality-20261012/` and the source-only priority queries
> in `results/u-zone-nonnull-source-20261012/`, compressed commands and outputs.
>
> **65 argument controls** pass, including eighteen new equality/offset cases;
> input instructions remain exact and stale facts are recomputed. The fixture's
> same SSA source produces no contract with the previous reader and one checked
> non-null argument with this rule. A fresh four-CPU KVM run admits its global
> reader at **56 processed instructions**; all **2,048 records** match the same C
> source run separately on native Linux. Both equality arms execute; the inferred
> argument is checked at its real global call. No source NULL check was inserted.
> Candidate image `537ff7025036` and native image `b068d04e3e74` are reused in
> place; the compressed identities retain full SHA-256 values.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-address-equality-20261012/canonical-explanation.log.gz`: ASSEMBLY	templates=537	failed_templates=0	unresolved_transfers=1	references=11206	raw_code_templates=8	module_code_bytes=1	module_failed=0	module_diagnostics=0	open_exported_scope=1
- `u-address-equality-20261012/prior-rule-fixture.log.gz`: ASSEMBLY	templates=0	failed_templates=0	unresolved_transfers=0	references=0	raw_code_templates=0	module_code_bytes=0	module_failed=0	module_diagnostics=0	open_exported_scope=0
- `u-address-equality-20261012/canonical-explanation.log.gz`: SUMMARY	functions=21482	pointer_arguments=29820	inferred=813	rounds=11	complete_image=1
- `u-address-equality-20261012/prior-rule-fixture.log.gz`: SUMMARY	functions=6	pointer_arguments=2	inferred=0	rounds=1	complete_image=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 32 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-address-equality-20261012.tar.gz.001.csv](u-address-equality-20261012.tar.gz.001.csv).

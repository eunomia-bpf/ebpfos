# u-null-select-20261012.tar.gz

Recorded 2026-10-10 from `results/u-null-select-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/null-select-20261012.md](../../archive/experiments/u-imports/null-select-20261012.md):

> Raw: `results/u-null-select-20261012/`, compressed commands, return codes,
> source tables, named WK/trace joins, identities, serial/verifier logs and
> guest outputs. `initial-and-fixture.tar.gz` preserves the superseded shape;
> `host-controls.tar.gz` and `compiler-sources.tar.gz` retain the small control
> inputs. The tool snapshot starts at `44923562b245`, with the changed header
> and tests overlaid; the baseline reader is the preceding shared-source tool.
> Canonical IR SHA-256 is `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
> Full image/object identities are in the CSV. No canonical IR, BTF or image
> was copied.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-null-select-20261012/before-field-controls.log.gz`: AssertionError: ('guarded-boolean-select', {'btf_id': '2', 'type': 'node', 'field': 'next', 'offset': '0', 'writes': '2', 'nulls': '0', 'maybe': '1', 'nonnull_candidates': '1', 'initializers': '0', 'unknown_writers': '0', 'candidate_nonnull': '0', 'effective_nullable': '1', 'proof_obligation': 'verify_all_writers_and_construction_publication', 'integer_addresses': '0'})
- `u-null-select-20261012/before-image.log.gz`: ASSEMBLY	templates=537	failed_templates=0	unresolved_transfers=1	references=11206	raw_code_templates=8	module_code_bytes=1	module_failed=0	module_diagnostics=0	open_exported_scope=1
- `u-null-select-20261012/before-image.log.gz`: SUMMARY	functions=21482	pointer_arguments=29820	inferred=1178	rounds=12	complete_image=1
- `u-null-select-20261012/affected-wk-rows.json.gz`: [12].admitted=false
- `u-null-select-20261012/affected-wk-rows.json.gz`: [12].own_body_verdict=not_checked
- `u-null-select-20261012/affected-wk-rows.json.gz`: [12].dependency_status=dependency not compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-null-select-20261012.tar.gz.001.csv](u-null-select-20261012.tar.gz.001.csv).

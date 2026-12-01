# u-null-joins-20261012.tar.gz

Recorded 2026-10-10 from `results/u-null-joins-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/null-joins-20261012.md](../../archive/experiments/u-imports/null-joins-20261012.md):

> Raw: `results/u-null-joins-20261012/`, compressed commands, return codes,
> source tables, source/BTF control inputs, exact fixture IR/object, image
> identities, native/candidate serial and verifier logs, and named WK/trace
> joins. `read-only-fixture.tar.gz` retains the earlier 53-instruction control.
> `host-controls.tar.gz`, `compiler-sources.tar.gz` and
> `busybox-loop-source-review.tar.gz` retain small scoped inputs. The compiler
> snapshot starts at `745140574`, with the changed C++ files/tests overlaid.
> Canonical IR SHA-256 is
> `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
> No canonical IR, BTF or image is copied. The full image and object hashes
> are in the CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-null-joins-20261012/before-field-controls.log.gz`: AssertionError: ('guarded-null-join', {'btf_id': '2', 'type': 'node', 'field': 'next', 'offset': '0', 'writes': '2', 'nulls': '0', 'maybe': '1', 'nonnull_candidates': '1', 'initializers': '0', 'unknown_writers': '0', 'candidate_nonnull': '0', 'effective_nullable': '1', 'proof_obligation': 'verify_all_writers_and_construction_publication', 'integer_addresses': '0'})
- `u-null-joins-20261012/after-fixture-facts.log.gz`: ASSEMBLY	templates=0	failed_templates=0	unresolved_transfers=0	references=0	raw_code_templates=0	module_code_bytes=0	module_failed=0	module_diagnostics=0	open_exported_scope=0
- `u-null-joins-20261012/after-fixture-facts.log.gz`: SUMMARY	functions=6	pointer_arguments=2	inferred=1	rounds=2	complete_image=1
- `u-null-joins-20261012/affected-wk-rows.json.gz`: [15].dependency_status=dependency not compiled
- `u-null-joins-20261012/prep-new-page-trace.json.gz`: first_failure=
- `u-null-joins-20261012/before-controls.log.gz`: mismatch source check of NULL select observed:

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-null-joins-20261012/facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-null-joins-20261012.tar.gz.001.csv](u-null-joins-20261012.tar.gz.001.csv).

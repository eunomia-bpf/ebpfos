# u-selected-pointer-checks-20261012.tar.gz

Recorded 2026-10-10 from `results/u-selected-pointer-checks-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/selected-pointer-20261012.md](../../archive/experiments/u-imports/selected-pointer-20261012.md):

> Raw: `results/u-selected-pointer-checks-20261012/`, compressed commands,
> complete serial/guest outputs, verifier logs, host controls, before/after
> source and writer tables, compiler sources, objects and input words.
> Run: selected-pointer-20261012.py.
> Compiler consumers use the frozen U snapshot with the shared proof overlaid;
> baseline readers are the preceding NULL-join tools. Candidate image
> `537ff7025036` and separate canonical native image `b068d04e3e74` are reused
> in place. Full identities are in the CSV. No canonical IR, BTF or image is
> copied.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-selected-pointer-checks-20261012/contracts-summary.txt.gz`: UNTRUSTED_NONNULL_COMPLETE cases=33 failures=0 executed=0
- `u-selected-pointer-checks-20261012/after-fixture-facts.log.gz`: ASSEMBLY	templates=0	failed_templates=0	unresolved_transfers=0	references=0	raw_code_templates=0	module_code_bytes=0	module_failed=0	module_diagnostics=0	open_exported_scope=0
- `u-selected-pointer-checks-20261012/contracts-summary.txt.gz`: UNTRUSTED_NONNULL case=primitive-null expected=0 admitted=0 errno=22 message=1 executed=0
- `u-selected-pointer-checks-20261012/contracts-summary.txt.gz`: UNTRUSTED_NONNULL case=primitive-scalar expected=0 admitted=0 errno=22 message=1 executed=0
- `u-selected-pointer-checks-20261012/contracts-summary.txt.gz`: UNTRUSTED_NONNULL case=typed-null expected=0 admitted=0 errno=22 message=1 executed=0
- `u-selected-pointer-checks-20261012/affected-wk-rows.json.gz`: [6].admitted=false
- `u-selected-pointer-checks-20261012/affected-wk-rows.json.gz`: [6].own_body_verdict=not_checked
- `u-selected-pointer-checks-20261012/affected-wk-rows.json.gz`: [6].dependency_status=dependency not compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 111 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-selected-pointer-checks-20261012/after-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-selected-pointer-checks-20261012/before-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-selected-pointer-checks-20261012.tar.gz.001.csv](u-selected-pointer-checks-20261012.tar.gz.001.csv), [u-selected-pointer-checks-20261012.tar.gz.002.csv](u-selected-pointer-checks-20261012.tar.gz.002.csv), [u-selected-pointer-checks-20261012.tar.gz.003.csv](u-selected-pointer-checks-20261012.tar.gz.003.csv), [u-selected-pointer-checks-20261012.tar.gz.004.csv](u-selected-pointer-checks-20261012.tar.gz.004.csv), [u-selected-pointer-checks-20261012.tar.gz.005.csv](u-selected-pointer-checks-20261012.tar.gz.005.csv), [u-selected-pointer-checks-20261012.tar.gz.006.csv](u-selected-pointer-checks-20261012.tar.gz.006.csv), [u-selected-pointer-checks-20261012.tar.gz.007.csv](u-selected-pointer-checks-20261012.tar.gz.007.csv), [u-selected-pointer-checks-20261012.tar.gz.008.csv](u-selected-pointer-checks-20261012.tar.gz.008.csv), [u-selected-pointer-checks-20261012.tar.gz.009.csv](u-selected-pointer-checks-20261012.tar.gz.009.csv), [u-selected-pointer-checks-20261012.tar.gz.010.csv](u-selected-pointer-checks-20261012.tar.gz.010.csv), [u-selected-pointer-checks-20261012.tar.gz.011.csv](u-selected-pointer-checks-20261012.tar.gz.011.csv), [u-selected-pointer-checks-20261012.tar.gz.012.csv](u-selected-pointer-checks-20261012.tar.gz.012.csv), [u-selected-pointer-checks-20261012.tar.gz.013.csv](u-selected-pointer-checks-20261012.tar.gz.013.csv), [u-selected-pointer-checks-20261012.tar.gz.014.csv](u-selected-pointer-checks-20261012.tar.gz.014.csv), [u-selected-pointer-checks-20261012.tar.gz.015.csv](u-selected-pointer-checks-20261012.tar.gz.015.csv), [u-selected-pointer-checks-20261012.tar.gz.016.csv](u-selected-pointer-checks-20261012.tar.gz.016.csv), [u-selected-pointer-checks-20261012.tar.gz.017.csv](u-selected-pointer-checks-20261012.tar.gz.017.csv), [u-selected-pointer-checks-20261012.tar.gz.018.csv](u-selected-pointer-checks-20261012.tar.gz.018.csv), [u-selected-pointer-checks-20261012.tar.gz.019.csv](u-selected-pointer-checks-20261012.tar.gz.019.csv), [u-selected-pointer-checks-20261012.tar.gz.020.csv](u-selected-pointer-checks-20261012.tar.gz.020.csv), [u-selected-pointer-checks-20261012.tar.gz.021.csv](u-selected-pointer-checks-20261012.tar.gz.021.csv), [u-selected-pointer-checks-20261012.tar.gz.022.csv](u-selected-pointer-checks-20261012.tar.gz.022.csv), [u-selected-pointer-checks-20261012.tar.gz.023.csv](u-selected-pointer-checks-20261012.tar.gz.023.csv), [u-selected-pointer-checks-20261012.tar.gz.024.csv](u-selected-pointer-checks-20261012.tar.gz.024.csv), [u-selected-pointer-checks-20261012.tar.gz.025.csv](u-selected-pointer-checks-20261012.tar.gz.025.csv), [u-selected-pointer-checks-20261012.tar.gz.026.csv](u-selected-pointer-checks-20261012.tar.gz.026.csv), [u-selected-pointer-checks-20261012.tar.gz.027.csv](u-selected-pointer-checks-20261012.tar.gz.027.csv), [u-selected-pointer-checks-20261012.tar.gz.028.csv](u-selected-pointer-checks-20261012.tar.gz.028.csv), [u-selected-pointer-checks-20261012.tar.gz.029.csv](u-selected-pointer-checks-20261012.tar.gz.029.csv), [u-selected-pointer-checks-20261012.tar.gz.030.csv](u-selected-pointer-checks-20261012.tar.gz.030.csv), [u-selected-pointer-checks-20261012.tar.gz.031.csv](u-selected-pointer-checks-20261012.tar.gz.031.csv), [u-selected-pointer-checks-20261012.tar.gz.032.csv](u-selected-pointer-checks-20261012.tar.gz.032.csv), [u-selected-pointer-checks-20261012.tar.gz.033.csv](u-selected-pointer-checks-20261012.tar.gz.033.csv), [u-selected-pointer-checks-20261012.tar.gz.034.csv](u-selected-pointer-checks-20261012.tar.gz.034.csv), [u-selected-pointer-checks-20261012.tar.gz.035.csv](u-selected-pointer-checks-20261012.tar.gz.035.csv), [u-selected-pointer-checks-20261012.tar.gz.036.csv](u-selected-pointer-checks-20261012.tar.gz.036.csv), [u-selected-pointer-checks-20261012.tar.gz.037.csv](u-selected-pointer-checks-20261012.tar.gz.037.csv), [u-selected-pointer-checks-20261012.tar.gz.038.csv](u-selected-pointer-checks-20261012.tar.gz.038.csv), [u-selected-pointer-checks-20261012.tar.gz.039.csv](u-selected-pointer-checks-20261012.tar.gz.039.csv), [u-selected-pointer-checks-20261012.tar.gz.040.csv](u-selected-pointer-checks-20261012.tar.gz.040.csv), [u-selected-pointer-checks-20261012.tar.gz.041.csv](u-selected-pointer-checks-20261012.tar.gz.041.csv).

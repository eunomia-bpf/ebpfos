# v-native-global-objects-20261015.tar.gz

Recorded 2026-10-10 from `results/v-native-global-objects-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-GLOBAL-OBJECTS-20261015.md](../../../experiments/v-verifier/NATIVE-GLOBAL-OBJECTS-20261015.md):

> Raw: `results/v-native-global-objects-20261015/`, including final receipts, prior diagnostic refusals, identities, body comparisons and checked `checks.tar.gz`. This isolates the product header on the preceding 70 typed units, with compiler source frozen at `bd2031a346` plus this rule; integration syntax also passes against `b4109c719`. It is not a newly executed full compiler pipeline. Final rebuilt group/differential artifacts match the executed hashes. LLVM18.1.3; unchanged L1 image `51a53f1c3344`; admission four CPUs/4GiB, differential four CPUs/1GiB; separate canonical native image `20261006-2d3e88d9f`. No kernel change, registration change, annotation exception or KOperation.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-global-objects-20261015/first-scope/verdicts.json.gz`: [0].failed_subprogram=null
- `v-native-global-objects-20261015/first-scope/verdicts.json.gz`: [1].failed_subprogram=null
- `v-native-global-objects-20261015/first-scope/verdicts.json.gz`: [0].admitted=false
- `v-native-global-objects-20261015/first-scope/verdicts.json.gz`: [0].own_body_verdict=not_checked
- `v-native-global-objects-20261015/whole-object-scope/verdicts.json.gz`: [139].subprogram_verdicts[0].instruction=20
- `v-native-global-objects-20261015/whole-object-scope/verdicts.json.gz`: [139].failed_subprogram=woken_wake_function
- `v-native-global-objects-20261015/whole-object-scope/verdicts.json.gz`: [139].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 531 regular files and read 86 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-native-global-objects-20261015/first-scope/added-source-writes.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-native-global-objects-20261015/added-source-writes.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-native-global-objects-20261015/whole-object-scope/added-source-writes.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-native-global-objects-20261015.tar.gz.001.csv](v-native-global-objects-20261015.tar.gz.001.csv), [v-native-global-objects-20261015.tar.gz.002.csv](v-native-global-objects-20261015.tar.gz.002.csv), [v-native-global-objects-20261015.tar.gz.003.csv](v-native-global-objects-20261015.tar.gz.003.csv), [v-native-global-objects-20261015.tar.gz.004.csv](v-native-global-objects-20261015.tar.gz.004.csv), [v-native-global-objects-20261015.tar.gz.005.csv](v-native-global-objects-20261015.tar.gz.005.csv), [v-native-global-objects-20261015.tar.gz.006.csv](v-native-global-objects-20261015.tar.gz.006.csv), [v-native-global-objects-20261015.tar.gz.007.csv](v-native-global-objects-20261015.tar.gz.007.csv), [v-native-global-objects-20261015.tar.gz.008.csv](v-native-global-objects-20261015.tar.gz.008.csv), [v-native-global-objects-20261015.tar.gz.009.csv](v-native-global-objects-20261015.tar.gz.009.csv), [v-native-global-objects-20261015.tar.gz.010.csv](v-native-global-objects-20261015.tar.gz.010.csv), [v-native-global-objects-20261015.tar.gz.011.csv](v-native-global-objects-20261015.tar.gz.011.csv), [v-native-global-objects-20261015.tar.gz.012.csv](v-native-global-objects-20261015.tar.gz.012.csv), [v-native-global-objects-20261015.tar.gz.013.csv](v-native-global-objects-20261015.tar.gz.013.csv), [v-native-global-objects-20261015.tar.gz.014.csv](v-native-global-objects-20261015.tar.gz.014.csv), [v-native-global-objects-20261015.tar.gz.015.csv](v-native-global-objects-20261015.tar.gz.015.csv), [v-native-global-objects-20261015.tar.gz.016.csv](v-native-global-objects-20261015.tar.gz.016.csv), [v-native-global-objects-20261015.tar.gz.017.csv](v-native-global-objects-20261015.tar.gz.017.csv), [v-native-global-objects-20261015.tar.gz.018.csv](v-native-global-objects-20261015.tar.gz.018.csv), [v-native-global-objects-20261015.tar.gz.019.csv](v-native-global-objects-20261015.tar.gz.019.csv), [v-native-global-objects-20261015.tar.gz.020.csv](v-native-global-objects-20261015.tar.gz.020.csv), [v-native-global-objects-20261015.tar.gz.021.csv](v-native-global-objects-20261015.tar.gz.021.csv), [v-native-global-objects-20261015.tar.gz.022.csv](v-native-global-objects-20261015.tar.gz.022.csv), [v-native-global-objects-20261015.tar.gz.023.csv](v-native-global-objects-20261015.tar.gz.023.csv), [v-native-global-objects-20261015.tar.gz.024.csv](v-native-global-objects-20261015.tar.gz.024.csv), [v-native-global-objects-20261015.tar.gz.025.csv](v-native-global-objects-20261015.tar.gz.025.csv).

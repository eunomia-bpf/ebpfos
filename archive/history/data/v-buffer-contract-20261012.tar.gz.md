# v-buffer-contract-20261012.tar.gz

Recorded 2026-10-10 from `results/v-buffer-contract-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BUFFER-CONTRACT-20261012.md](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md):

> # Sized global byte-buffer contract
>
> Raw: `results/v-buffer-contract-20261012/`. Key CSV. Kernel patch `e538a77cc`; compiler/caller fixes through `0138e9070`.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Image-gated source buffer/count descriptions; shared kfunc size checks on compiled globals; unchanged base/count forwarding to REP | **+0** in WK’s candidate two-hub check/CSV; next containing full run pending | **8,192/8,192** separate-native REP pairs match; 1,432 distinct outputs |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-buffer-contract-20261012/hub-comparison-host.json.gz`: omitted_prior_rows_not_counted=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-buffer-contract-20261012.tar.gz.001.csv](v-buffer-contract-20261012.tar.gz.001.csv).

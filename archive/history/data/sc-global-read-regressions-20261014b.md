# sc-global-read-regressions-20261014b

Recorded 2026-10-10 from `results/sc-global-read-regressions-20261014b`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/FINAL-INITIALIZER-LIVENESS-20261014.md](../../archive/experiments/sc-static-calls/FINAL-INITIALIZER-LIVENESS-20261014.md):

> Frozen `a472e48b1` overlay over WK `140dbc3c1`, LLVM 18.1.3,
> image `51a53f1c3344`, 4 CPUs/4096 MiB; limits unchanged. M2's existing
> reachability tool gives overlapping source reach: 1576 CORE/14856 image/838
> BusyBox, not predicted admissions. WK owns full barrier/closure acceptance.
> Raw commands, failed preliminary checks, coherent source snapshots and the
> complete KVM triplet: `results/sc-global-read-regressions-20261014b/`
> (`evidence.tar.gz`, `normalization-only.tar.gz`, `kvm/`). No entry executes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-global-read-regressions-20261014b/verdicts.json.gz`: [0].failed_subprogram=null
- `sc-global-read-regressions-20261014b/summary.json.gz`: unchanged_first_failures=23
- `sc-global-read-regressions-20261014b/verdicts.json.gz`: [0].admitted=false
- `sc-global-read-regressions-20261014b/verdicts.json.gz`: [0].own_body_verdict=not_checked
- `sc-global-read-regressions-20261014b/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=1ce56fc4fb354cccb2f5355ca2b2c5ff9b16a68ce354416f272909455776e2c6
- `sc-global-read-regressions-20261014b/validation.json.gz`: summary.unchanged_first_failures=23
- `sc-global-read-regressions-20261014b/validation.json.gz`: current_source.overlay.tools/componentizer/btf_type_pass.cpp=1ce56fc4fb354cccb2f5355ca2b2c5ff9b16a68ce354416f272909455776e2c6

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 19 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-global-read-regressions-20261014b/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-global-read-regressions-20261014b.001.csv](sc-global-read-regressions-20261014b.001.csv).

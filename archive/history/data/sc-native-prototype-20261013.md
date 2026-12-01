# sc-native-prototype-20261013

Recorded 2026-10-10 from `results/sc-native-prototype-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-PROTOTYPES-20261013.md](../../archive/experiments/sc-static-calls/NATIVE-PROTOTYPES-20261013.md):

> Key CSV. Compressed raw:
> `results/sc-native-prototype-20261013/evidence.tar.gz`.
> Only four original bodies were materialized across the two inputs; no whole-image
> pass, KVM or canonical asset copy. Native-image IDs are not reused in source BTF;
> complete logical types and physical ABI must match. Abbreviated record graphs
> remain unresolved. Existing native entries and opaque memory effects remain.
> Call priorities still lead with delay
> (844 BusyBox / 1,586 CORE / 14,977 image roots, overlapping). WK `184705` lists
> 13,396 compiled delay blockers and 13,383 for devres release; shared unknown
> writers keep the principal sets open. Its ten admission losses route to V,
> with no BusyBox closure loss. This rule postdates that recipe; acceptance awaits
> WK. Latest headline: **3,235 admitted / 2,994 closure-complete**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-prototype-20261013/parent-publication.json.gz`: content_sha256.tools/componentizer/static_calls/pass.cpp=06182bc8fb7d31356769274b2b233c88e1995a87bd66c728c5d83f56abd32cf4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-prototype-20261013.001.csv](sc-native-prototype-20261013.001.csv).

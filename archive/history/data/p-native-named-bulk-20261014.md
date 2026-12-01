# p-native-named-bulk-20261014

Recorded 2026-10-10 from `results/p-native-named-bulk-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-next-layer-bulk-20261014.md](../../../experiments/p-asm-files/native-next-layer-bulk-20261014.md):

> Raw `results/p-native-next-layer-bulk-20261014/` retains the original registry-only
> KVM boot (registration0; extra unenabled-debug-log script check1). Raw
> `results/p-native-named-bulk-20261014/` retains the corrected final-image census,
> controls and withdrawn name-registration patch. The cached selector stopped at
> the name error: all26 “needs alias” cases also lack exact FUNC/code in both the
> preceding and final image. The396 refusals overlap:232 missing FUNC,180 missing
> code,171 non-live,26 invalid C identifiers. Exact owning-source identities are
> required; suffix stripping or guessed prototypes are withheld. Registration
> count/definitions/image stay unchanged. This host-only correction adds no KVM,
> admission or execution; both raw directories remain compressed until their
> analysis and CSVs are pushed. Canonical assets are borrowed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-named-bulk-20261014/strict-census.json.gz`: entries[30].status=failed
- `p-native-named-bulk-20261014/strict-census.json.gz`: entries[44].status=failed
- `p-native-named-bulk-20261014/strict-selector-controls.log.gz`: 5009 rows: 5003 added; existing flags/duplicate/missing/lifetime/alias exclusions PASS
- `p-native-named-bulk-20261014/strict-selector-controls.log.gz`: CSV quoting, newline, TSV/plain list, native mapping and malformed-table controls PASS
- `p-native-named-bulk-20261014/strict-selector-controls.log.gz`: ambiguous BTF and missing original code refused PASS
- `p-native-named-bulk-20261014/selection.json.gz`: failed=26
- `p-native-named-bulk-20261014/readback-counts.json.gz`: failed=396
- `p-native-named-bulk-20261014/readback-counts.json.gz`: new_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-named-bulk-20261014.001.csv](p-native-named-bulk-20261014.001.csv), [p-native-named-bulk-20261014.002.csv](p-native-named-bulk-20261014.002.csv), [p-native-named-bulk-20261014.003.csv](p-native-named-bulk-20261014.003.csv).

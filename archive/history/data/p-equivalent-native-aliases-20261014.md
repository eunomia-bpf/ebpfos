# p-equivalent-native-aliases-20261014

Recorded 2026-10-10 from `results/p-equivalent-native-aliases-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-equivalent-aliases-20261014.md](../../../experiments/p-asm-files/native-equivalent-aliases-20261014.md):

> Compressed host raw: `results/p-equivalent-native-aliases-20261014/`.
> It contains the complete group query, controls, selected-unit extraction,
> paired caller imports and prototype diagnostics. A strict metadata-node-ID
> comparison initially finds zero despite equal bodies. Two deliberately swapped
> nominal pointer prototypes pass the host physical-ABI importer: this is not
> stock admission. The generator reuses the logical source graph comparator;
> actual BTF and stock call contracts remain mandatory. V retains pointer/extent
> work; SC retains indirect target closure. Largest remaining synthetic varargs
> boundary gap covers 40 BusyBox paths and is not an original native symbol.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-equivalent-native-aliases-20261014/build.log.gz`: /tmp/p-equivalent-native-aliases-20261014/query.cpp:11:299: error: member access into incomplete type 'llvm::Module'
- `p-equivalent-native-aliases-20261014/build.log.gz`: /tmp/p-equivalent-native-aliases-20261014/query.cpp:11:397: error: member access into incomplete type 'llvm::Module'
- `p-equivalent-native-aliases-20261014/controls-final.log.gz`: 10 generic controls PASS: body/global/callee/store/source/attribute/address/provider differences refuse; metadata node identity does not substitute for the mandatory image ABI check
- `p-equivalent-native-aliases-20261014/controls.log.gz`: 8 generic controls PASS: body/global/source/attribute/address/provider differences refuse; metadata node identity does not substitute for the mandatory image ABI check
- `p-equivalent-native-aliases-20261014/controls-final11.log.gz`: 11 generic controls PASS: body/global/callee/store/source/logical-type/attribute/address/provider differences refuse; metadata node identity does not substitute for the mandatory image ABI check
- `p-equivalent-native-aliases-20261014/selection.json.gz`: entries[13].status=refused
- `p-equivalent-native-aliases-20261014/selection.json.gz`: entries[14].reason=no identical registered source body
- `p-equivalent-native-aliases-20261014/selection.json.gz`: entries[14].status=refused

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-equivalent-native-aliases-20261014/callers/functions-0.tsv.gz: scalar small_rows[0][2] too large for a key-data record
- p-equivalent-native-aliases-20261014/callers/functions-0.tsv.gz: scalar small_rows[1][2] too large for a key-data record
- p-equivalent-native-aliases-20261014/units/functions-0.tsv.gz: scalar small_rows[0][2] too large for a key-data record
- p-equivalent-native-aliases-20261014/units/functions-0.tsv.gz: scalar small_rows[1][2] too large for a key-data record

CSV extracts: [p-equivalent-native-aliases-20261014.001.csv](p-equivalent-native-aliases-20261014.001.csv).

# sc-entry-slots-20261017

Recorded 2026-10-10 from `results/sc-entry-slots-20261017`. Run date 2026-10-17 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017.md](../../archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017.md):

> All 56 functions, counts, identities, LLVM/stock patcher mismatch. Raw `results/sc-entry-slots-20261017/` retains frozen sources/tools, derived native IR, scoped objects and compressed receipts, including setup failures. Canonical inputs were not copied. Apply the tool to the current coalesced native source before image preparation; this diagnostic uses the pinned SC native IR, not a new canonical cohort. WK/RT acceptance remains pending. The independent RT log retry adds pcpu outside the scheduler; no SC gain is inferred.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-entry-slots-20261017/machine-prefixes.json.gz`: [0].status=reserved
- `sc-entry-slots-20261017/machine-prefixes.json.gz`: [1].status=reserved
- `sc-entry-slots-20261017/machine-prefixes.json.gz`: [2].status=reserved
- `sc-entry-slots-20261017/publication.json.gz`: staged.archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017-counts.csv.mode=100644
- `sc-entry-slots-20261017/publication.json.gz`: staged.archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017-counts.csv.oid=70fabac22a5a32a0a19fcdcb119c9d1356150a55
- `sc-entry-slots-20261017/publication.json.gz`: staged.archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017-counts.csv.sha256=37ca61777f7a2e87f660777ad59437e3a88e6a2d7062a7099fe9a5cbd27f5286

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-entry-slots-20261017.001.csv](sc-entry-slots-20261017.001.csv).

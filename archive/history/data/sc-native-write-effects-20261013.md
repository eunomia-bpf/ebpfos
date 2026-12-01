# sc-native-write-effects-20261013

Recorded 2026-10-10 from `results/sc-native-write-effects-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-READ-EFFECTS-20261013.md](../../archive/experiments/sc-static-calls/NATIVE-READ-EFFECTS-20261013.md):

> CSV extract. Raw:
> `results/sc-native-write-effects-20261013/evidence.tar.gz`. Canonical assets
> were read in place. The affected callers reach 841 BusyBox, 1,579 CORE and
> 14,948 image roots (overlapping), using WK's saved graph and shared reachability
> tool. Leading target barriers
> remain delay, clock, xattr and wait; other unknown writes keep their sets open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-write-effects-20261013/context.json.gz`: initial_failure=effect-controls.log: volatile-load positive assertion 96; shell diagnostic reported abort 134; final controls pass
- `sc-native-write-effects-20261013/context.json.gz`: snapshot.shared_pass_overlay=native read-only marker only; foreign TypeRecovery hunks excluded
- `sc-native-write-effects-20261013/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=f5a3b231cc92d2833aa145a295527bea86a6547c210d0b35047e6c00280f159c

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-write-effects-20261013.001.csv](sc-native-write-effects-20261013.001.csv).

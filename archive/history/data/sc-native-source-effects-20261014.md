# sc-native-source-effects-20261014

Recorded 2026-10-10 from `results/sc-native-source-effects-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-SOURCE-EFFECTS-20261014.md](../../archive/experiments/sc-static-calls/NATIVE-SOURCE-EFFECTS-20261014.md):

> M2's existing tool gives overlapping source reach: **1,579 CORE / 14,860 image /
> 840 BusyBox**. This predicts no admissions; the leading 75-root target group
> still has other unknown writers. The scope reads canonical IR in place;
> 40 names exist, 19 have bodies, and three satisfy the new proof.
> Complete screen and call-site CSV.
> LLVM 18.1.3; frozen baseline `68454b464`; native image `fd75117ab8d1`.
> Compressed commands, source snapshots, failed checks and final comparisons:
> `results/sc-native-source-effects-20261014/evidence.tar.gz`. No new KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-source-effects-20261014/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=99fffa60cabaf2dcb62f5b98dccb4c4fc5dad16ad8cc36f7c01c6aa78313ea52
- `sc-native-source-effects-20261014/validation.json.gz`: verdict=PASS
- `sc-native-source-effects-20261014/validation.json.gz`: newly_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-native-source-effects-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-native-source-effects-20261014.001.csv](sc-native-source-effects-20261014.001.csv).

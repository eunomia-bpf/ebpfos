# v-native-contracts-before-reads-20261015.tar.gz

Recorded 2026-10-10 from `results/v-native-contracts-before-reads-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md](../../../experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md):

> Raw: `results/v-native-contracts-before-reads-20261015/`, including saved candidate patch, full group receipts and checked compressed build archive. Initial host-only screens and failed diagnostic builds remain; none supplies admission credit. The kernel static libbpf archive failed shared-plugin linkage; the existing shared-soname recipe repaired it. Canonical inputs/images stayed borrowed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-contracts-before-reads-20261015/verdicts.json.gz`: [0].verdict.failed_subprogram=__default_send_IPI_dest_field
- `v-native-contracts-before-reads-20261015/verdicts.json.gz`: [0].verdict.load_verification=verifier_failure
- `v-native-contracts-before-reads-20261015/verdicts.json.gz`: [0].verdict.admitted=false
- `v-native-contracts-before-reads-20261015/verdicts.json.gz`: [0].verdict.closure_complete=false
- `v-native-contracts-before-reads-20261015/verdicts.json.gz`: [0].verdict.compiled=true
- `v-native-contracts-before-reads-20261015/summary.json.gz`: input_pass_instruction_bodies_equal=67
- `v-native-contracts-before-reads-20261015/identity.json.gz`: added_pass_source_pin=72cdb5acc652f36695052561411f74097228678f
- `v-native-contracts-before-reads-20261015/identity.json.gz`: tools.toolkit/loop-counts.so=9671eb6a83aa1b1c021f435753d075350bf9d3edf0512a03271dbe579450415f

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 151 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-native-contracts-before-reads-20261015/publication-before-push.json.gz: scalar staged_diff too large for a key-data record

CSV extracts: [v-native-contracts-before-reads-20261015.tar.gz.001.csv](v-native-contracts-before-reads-20261015.tar.gz.001.csv), [v-native-contracts-before-reads-20261015.tar.gz.002.csv](v-native-contracts-before-reads-20261015.tar.gz.002.csv).

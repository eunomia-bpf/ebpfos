# v-composed-native-inputs-20261014.tar.gz

Recorded 2026-10-10 from `results/v-composed-native-inputs-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/COMPOSED-NATIVE-INPUTS-20261015.md](../../../experiments/v-verifier/COMPOSED-NATIVE-INPUTS-20261015.md):

> Raw: `results/v-composed-native-inputs-20261014/`, including paired receipts, identities, differential logs and checked `checks.tar.gz`. Driver dependencies are frozen from `6d2a2339e` plus this rule; both arms use the same prior type plugin, LLVM18.1.3, image `51a53f1c3344` and field table including the preceding landed source-atomic spans. Admission guest: four CPUs/4GiB, unchanged limits. Differential guests: four CPUs/1GiB; native image `20261006-2d3e88d9f` and the same L1 image.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-composed-native-inputs-20261014/publication-and-retirement.json.gz`: archive.mismatches=0
- `v-composed-native-inputs-20261014/verdicts.json.gz`: [0].failed_subprogram=null
- `v-composed-native-inputs-20261014/verdicts.json.gz`: [0].admitted=false
- `v-composed-native-inputs-20261014/build-files.json.gz`: source/tools/componentizer/plan/x86_ir_pass.cpp=315f82fc49ffb7f41d81a1c89fa906c355c078d7cd5b92497d128d603b2b8075
- `v-composed-native-inputs-20261014/build-files.json.gz`: source/tools/componentizer/sections/pass.cpp=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `v-composed-native-inputs-20261014/build-files.json.gz`: source/tools/componentizer/static_calls/pass.cpp=7113cdaa162bff908086a40108c5faee873a8717d1afcd0f089a35585d1fdcf7

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 177 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-composed-native-inputs-20261014.tar.gz.001.csv](v-composed-native-inputs-20261014.tar.gz.001.csv), [v-composed-native-inputs-20261014.tar.gz.002.csv](v-composed-native-inputs-20261014.tar.gz.002.csv), [v-composed-native-inputs-20261014.tar.gz.003.csv](v-composed-native-inputs-20261014.tar.gz.003.csv), [v-composed-native-inputs-20261014.tar.gz.004.csv](v-composed-native-inputs-20261014.tar.gz.004.csv), [v-composed-native-inputs-20261014.tar.gz.005.csv](v-composed-native-inputs-20261014.tar.gz.005.csv), [v-composed-native-inputs-20261014.tar.gz.006.csv](v-composed-native-inputs-20261014.tar.gz.006.csv), [v-composed-native-inputs-20261014.tar.gz.007.csv](v-composed-native-inputs-20261014.tar.gz.007.csv), [v-composed-native-inputs-20261014.tar.gz.008.csv](v-composed-native-inputs-20261014.tar.gz.008.csv), [v-composed-native-inputs-20261014.tar.gz.009.csv](v-composed-native-inputs-20261014.tar.gz.009.csv), [v-composed-native-inputs-20261014.tar.gz.010.csv](v-composed-native-inputs-20261014.tar.gz.010.csv).

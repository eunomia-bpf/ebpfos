# v-native-address-observations-20261015.tar.gz

Recorded 2026-10-10 from `results/v-native-address-observations-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-SCALAR-OBSERVATIONS-20261015.md](../../../experiments/v-verifier/NATIVE-SCALAR-OBSERVATIONS-20261015.md):

> Raw: `results/v-native-address-observations-20261015/`, `kvm/1.serial.gz`, `kvm/1.tar.gz`, `verdicts.json.gz`, `summary.json.gz`, `checks.tar.gz`. Frozen sourceec7c39cbe plus the numeric-use rule; saved driver-before-lowering prefixes/tools come from `results/v-typed-writer-contracts-20261015/checks.tar.gz`. Canonical IR/BTF/images are read in place; no full/module batch or entry differential is launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-address-observations-20261015/verdicts.json.gz`: [0].failed_subprogram=null
- `v-native-address-observations-20261015/verdicts.json.gz`: [1].subprogram_verdicts[0].verdict=rejected
- `v-native-address-observations-20261015/archive-files.json.gz`: runner-source/experiments/wk-whole-kernel/STATUS.md.bytes=7726
- `v-native-address-observations-20261015/archive-files.json.gz`: runner-source/experiments/wk-whole-kernel/STATUS.md.sha256=8f64444edeb7240f00ee60f8e7fe6da09b67333472183a7dcd86e23055615bca
- `v-native-address-observations-20261015/archive-files.json.gz`: runner-source/tools/eval/whole_image/single_pass_benchmark.py.bytes=10389
- `v-native-address-observations-20261015/summary.json.gz`: programs[36].newly_admitted=0
- `v-native-address-observations-20261015/summary.json.gz`: programs[37].newly_admitted=0
- `v-native-address-observations-20261015/summary.json.gz`: programs[38].newly_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-address-observations-20261015.tar.gz.001.csv](v-native-address-observations-20261015.tar.gz.001.csv), [v-native-address-observations-20261015.tar.gz.002.csv](v-native-address-observations-20261015.tar.gz.002.csv), [v-native-address-observations-20261015.tar.gz.003.csv](v-native-address-observations-20261015.tar.gz.003.csv).

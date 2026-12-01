# v-null-check-cost-20261015

Recorded 2026-10-10 from `results/v-null-check-cost-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v null check cost 20261015. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-null-check-cost-20261015/11663-baseline.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/baseline.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11663/actual-codegen-input.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11663/baseline-new.bc"], "rc": 0}
- `v-null-check-cost-20261015/12216-baseline.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/baseline.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/12216/actual-codegen-input.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/12216/baseline-new.bc"], "rc": 0}
- `v-null-check-cost-20261015/5827-candidate.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/candidate.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/5827/actual-codegen-input.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/5827/candidate-new.bc"], "rc": 0}
- `v-null-check-cost-20261015/11971-candidate.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/candidate.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11971/actual-codegen-input.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11971/candidate-new.bc"], "rc": 0}
- `v-null-check-cost-20261015/14248-baseline.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/baseline.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/14248/actual-codegen-input.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/14248/baseline-new.bc"], "rc": 0}
- `v-null-check-cost-20261015/11971-repeat.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-null-check-cost-20261015/candidate.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11971/candidate-new.bc", "-o", "/workspaces/repository/.build/v-null-check-cost-20261015/inputs/11971/repeat.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 289 regular files and read 290 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-null-check-cost-20261015/11663-baseline.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/12216-baseline.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/5827-candidate.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/19176-baseline.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/12404-candidate.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/14411-baseline.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/13331-candidate.json.gz: JSON parsing failed; preserved diagnostic lines only
- v-null-check-cost-20261015/12404-repeat.json.gz: JSON parsing failed; preserved diagnostic lines only

144 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [v-null-check-cost-20261015.001.csv](v-null-check-cost-20261015.001.csv).

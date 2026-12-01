# v-context-memory-contracts-20261015.tar.gz

Recorded 2026-10-10 from `results/v-context-memory-contracts-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md](../../../experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md):

> Raw: `results/v-context-memory-contracts-20261015/`, including paired objects/logs, comparisons, failed preparations and compressed build. Initial preparation omitted the captured native-inline input; the corrected input matches WK's hash. After WK retired its scratch tree, exact cached program prefixes supplied the completed comparison. A separate current-source diagnostic accidentally included foreign, uncommitted includes; the corrected build uses committed source plus only this rule.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-context-memory-contracts-20261015/verdicts.json.gz`: [0].failed_subprogram=null
- `v-context-memory-contracts-20261015/verdicts.json.gz`: [1].failed_subprogram=null
- `v-context-memory-contracts-20261015/initial-missing-inline/baseline/compile/14186/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/v-required-before-reads-20261015/baseline/roots/14186/types.bc", "-o", "/workspaces/repository/.build/v-required-before-reads-20261015/baseline/roots/14186/assembly-requirements.bc"], "rc": 0}
- `v-context-memory-contracts-20261015/initial-missing-inline/baseline/compile/14186/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/v-required-before-reads-20261015/baseline/roots/14186/idioms.bc", "-o", "/workspaces/repository/.build/v-required-before-reads-20261015/baseline/roots/14186/assembly.bc"], "rc": 0}
- `v-context-memory-contracts-20261015/initial-missing-inline/baseline/compile/14186/optimize.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/memory.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/bounds.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/cttz.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/returns.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/offsets.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/loop-counts.so
- `v-context-memory-contracts-20261015/group.json.gz`: [68].subprogram_verdicts[0].subprogram=1
- `v-context-memory-contracts-20261015/group.json.gz`: [68].subprogram_verdicts[0].verdict=rejected
- `v-context-memory-contracts-20261015/group.json.gz`: [68].verdict_cache_key=eab3fff2f169c0ca4f71817f8dc151d910c00d2c7cb6c49d5640f190d9d696ff

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,791 regular files and read 955 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-context-memory-contracts-20261015.tar.gz.001.csv](v-context-memory-contracts-20261015.tar.gz.001.csv), [v-context-memory-contracts-20261015.tar.gz.002.csv](v-context-memory-contracts-20261015.tar.gz.002.csv), [v-context-memory-contracts-20261015.tar.gz.003.csv](v-context-memory-contracts-20261015.tar.gz.003.csv), [v-context-memory-contracts-20261015.tar.gz.004.csv](v-context-memory-contracts-20261015.tar.gz.004.csv).

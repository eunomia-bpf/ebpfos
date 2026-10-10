# v-type-forward-20261009.tar.gz

Recorded 2026-10-10 from `results/v-type-forward-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 20,643,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Read-contract raw: `results/v-type-forward-20261009.tar.gz` (contract tests,
> whole-image preparation/LLVM checks, core compiler comparisons and WK rows,
> separate native/eBPF KVM boots, baseline stack-argument failure, source/compiler
> snapshots). Core execution and WK admission increase remain unmeasured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-type-forward-20261009/host/read-bad-link.log`: component unit source type mismatch: root
- `v-type-forward-20261009/host/unused-bad-link.log`: component unit source type mismatch: root
- `v-type-forward-20261009/differential.log`: {"entry": "six_with_copy", "paired_cases": 4096, "differences": 0, "distinct_results": 2080}
- `v-type-forward-20261009/differential/bpf-argument-types.log`: {"call_parameters":31,"container_relations":0,"field_accesses":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"unused_pointer_operands":3}
- `v-type-forward-20261009/differential/bpf-kvm.log`: ADMITTED btf=13 functions=6 globals=14 instructions=163
- `v-type-forward-20261009/wk-rows.json`: [1].admitted=false
- `v-type-forward-20261009/core-before/__ftrace_set_clr_event_nolock/functions-0.tsv`: rows=1
- `v-type-forward-20261009/core-before/__ftrace_set_clr_event/functions-0.tsv`: rows=1

The extract contains 12,843 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,197 regular files and read 319 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-type-forward-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-forward-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-forward-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-forward-20261009/compiler-source/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-type-forward-20261009.tar.gz.001.csv](v-type-forward-20261009.tar.gz.001.csv), [v-type-forward-20261009.tar.gz.002.csv](v-type-forward-20261009.tar.gz.002.csv), [v-type-forward-20261009.tar.gz.003.csv](v-type-forward-20261009.tar.gz.003.csv).

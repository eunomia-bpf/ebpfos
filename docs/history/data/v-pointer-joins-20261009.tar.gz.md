# v-pointer-joins-20261009.tar.gz

Recorded 2026-10-10 from `results/v-pointer-joins-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 12,808,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Local-slot raw: `results/v-pointer-joins-20261009.tar.gz` (whole-image comparison,
> core input/lowering, slot and incoming-copy tests, exact compiler sources/binaries,
> separate KVM logs/comparison and baseline rejection). Types built from clean
> `da5d495e` plus this rule; other stages frozen from WK `181325`. Image #108 is
> referenced in place. The initial control lacked assignment-marker support and
> rejected; only the final comparison executed 4,096 pairs. WK's active compiler
> includes regression repairs `a03e02b1`/`480d7d97`; their admission recovery is pending.

Recorded command/input/tool observations:

- `v-pointer-joins-20261009/differential-baseline-command.log`: Traceback (most recent call last):
- `v-pointer-joins-20261009/differential-baseline-command.log`: File "/workspaces/repository/experiments/v-verifier/run-scalar-differential.py", line 331, in <module>
- `v-pointer-joins-20261009/differential-baseline-command.log`: main()

Observed results (source statements, including failed attempts):

- `v-pointer-joins-20261009/differential-baseline-command.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-pointer-joins-20261009/wk-relevant-rows.json`: [2].failed_subprogram=refcount_inc.3570
- `v-pointer-joins-20261009/incoming-copy-regressions/check.log`: unbounded 0 0
- `v-pointer-joins-20261009/differential-final/bpf-argument-types.log`: {"call_parameters":21,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":10,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-pointer-joins-20261009/differential-final/bpf-kvm.log`: ADMITTED btf=13 functions=5 globals=24 instructions=93
- `v-pointer-joins-20261009/compiler-source/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `v-pointer-joins-20261009/compiler-source/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `v-pointer-joins-20261009/compiler-source/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The extract contains 21,971 observation/field/table rows from 28 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,366 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-pointer-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-joins-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-pointer-joins-20261009.tar.gz.001.csv](v-pointer-joins-20261009.tar.gz.001.csv), [v-pointer-joins-20261009.tar.gz.002.csv](v-pointer-joins-20261009.tar.gz.002.csv), [v-pointer-joins-20261009.tar.gz.003.csv](v-pointer-joins-20261009.tar.gz.003.csv), [v-pointer-joins-20261009.tar.gz.004.csv](v-pointer-joins-20261009.tar.gz.004.csv), [v-pointer-joins-20261009.tar.gz.005.csv](v-pointer-joins-20261009.tar.gz.005.csv).

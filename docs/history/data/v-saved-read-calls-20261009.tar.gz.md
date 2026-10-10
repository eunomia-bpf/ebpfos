# v-saved-read-calls-20261009.tar.gz

Recorded 2026-10-10 from `results/v-saved-read-calls-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 15,470,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Saved-read call raw: `results/v-saved-read-calls-20261009.tar.gz` (whole-image
> writer comparison, core before/after objects and exact stages, source/callee
> exclusion tests, separate KVM logs/comparison, baseline rejection and initial
> name-query failure). Types and preparation built from clean `f4c71ab5` plus this
> rule; other stages frozen from WK `181325`. Image #108 is referenced in place.
> WK admission and regression recovery remain pending its next full run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-saved-read-calls-20261009/differential-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-saved-read-calls-20261009/baseline-source/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-saved-read-calls-20261009/differential/bpf-argument-types.log`: {"call_parameters":21,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":6,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-saved-read-calls-20261009/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=23 instructions=87
- `v-saved-read-calls-20261009/differential/stock-verifier.log`: processed 124 insns (limit 1000000) max_states_per_insn 1 total_states 8 peak_states 8 mark_read 0
- `v-saved-read-calls-20261009/compiler-source/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs
- `v-saved-read-calls-20261009/wk-frozen-identity.json`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb
- `v-saved-read-calls-20261009/copy-tests/check.log`: unbounded 0 0

The extract contains 21,319 observation/field/table rows from 29 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,369 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-saved-read-calls-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-saved-read-calls-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-saved-read-calls-20261009.tar.gz.001.csv](v-saved-read-calls-20261009.tar.gz.001.csv), [v-saved-read-calls-20261009.tar.gz.002.csv](v-saved-read-calls-20261009.tar.gz.002.csv), [v-saved-read-calls-20261009.tar.gz.003.csv](v-saved-read-calls-20261009.tar.gz.003.csv), [v-saved-read-calls-20261009.tar.gz.004.csv](v-saved-read-calls-20261009.tar.gz.004.csv), [v-saved-read-calls-20261009.tar.gz.005.csv](v-saved-read-calls-20261009.tar.gz.005.csv).

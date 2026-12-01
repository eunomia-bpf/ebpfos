# v-copy-nonnull-order-20261012

Recorded 2026-10-10 from `results/v-copy-nonnull-order-20261012`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/COPY-NULLABILITY-20261012.md](../../../experiments/v-verifier/COPY-NULLABILITY-20261012.md):

> # Copy nullability
>
> Raw: `results/v-copy-nullability-20261012/` and `results/v-copy-nonnull-order-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Carry U’s checked nonnull facts with buffer size/read-only and register roles | 0 in WK’s two-hub scope; containing full run pending | 2,048/2,048 separate-native pairs; 26 role controls plus original source call |
> | Schedule U’s source facts before MC register variants | WK containing check pending | 2,048/2,048 fresh separate-native pairs; 29 role controls plus original source call |
> | Preserve the terminal nullable trusted-argument diagnostic | 0; reporting repair | Two host controls and exact real-KVM receipt replay |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-copy-nonnull-order-20261012/frozen-recipes-initial.log.gz`: FAIL: test_ambiguous_or_absent_historical_recipe_refuses (test_hub_sources.AssemblyRecipes.test_ambiguous_or_absent_historical_recipe_refuses) (text="argv=['-passes=ebpfos-asm-file-batch,verify', '-passes=other,ebpfos-asm-file-batch,verify']\n")
- `v-copy-nonnull-order-20261012/frozen-recipes-initial.log.gz`: AssertionError: ValueError not raised
- `v-copy-nonnull-order-20261012/differential.log.gz`: {"entry": "copy_fixed_width", "paired_cases": 2048, "differences": 0, "distinct_results": 883}
- `v-copy-nonnull-order-20261012/frozen-recipes-initial.log.gz`: with self.subTest(text=text), self.assertRaisesRegex(ValueError,'unique assembly pass'):
- `v-copy-nonnull-order-20261012/control-types.log.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-copy-nonnull-order-20261012/differential/stock-verifier.log.gz`: processed 1637 insns (limit 1000000) max_states_per_insn 5 total_states 54 peak_states 45 mark_read 0
- `v-copy-nonnull-order-20261012/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=2 globals=2 instructions=423

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-copy-nonnull-order-20261012/role-controls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-copy-nonnull-order-20261012/initial-role-controls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-copy-nonnull-order-20261012/before-direct-call-debug-role-controls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-copy-nonnull-order-20261012/role-original.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-copy-nonnull-order-20261012.001.csv](v-copy-nonnull-order-20261012.001.csv).

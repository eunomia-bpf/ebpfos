# v-nonnull-call-proof-20261011.tar.gz

Recorded 2026-10-10 from `results/v-nonnull-call-proof-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NONNULL-CALL-PROOF-20261011.md](../../../experiments/v-verifier/NONNULL-CALL-PROOF-20261011.md):

> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Defer unknown LLVM nonzero proofs to L1; preserve BTF contracts and instructions; reject direct NULL early | Pending WK's next containing full run; 75 prior types-stage failures targeted | 8,192 separate native/eBPF KVM pairs, zero differences in all six observation words |
>
> Key CSV. Raw: `results/v-nonnull-call-proof-20261011/`, retained compressed as `results/v-nonnull-call-proof-20261011.tar.gz`.
>
> WK `111520Z` reports 17,217 compiled / 2,962 own-body admitted / 2,734 closure-complete with predecessor plugins. The saved per-function table supplies all 75 candidate rows. `regsafe`, `regs_exact`, `init_scattered_cpuid_features` and `inat_get_avx_attribute` remain admitted. is_x86_event remains open: its nullable pmu field has an actual NULL writer and lacks checked use-phase evidence. No new field/provenance contract is added.

Recorded command/input/tool observations:

- `v-nonnull-call-proof-20261011/LITERAL_NULL-contracts.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/candidate-subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/results/v-nonnull-call-proof-20261011/negative-build/LITERAL_NULL.bc -o /workspaces/repository/results/v-nonnull-call-proof-20261011/negative-build/LITERAL_NULL-typed.bc
- `v-nonnull-call-proof-20261011/ZSTD_initStaticDCtx-baseline-types.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/types.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/abi.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/arg-packets.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/froz
- `v-nonnull-call-proof-20261011/get_cpu_cap-baseline-types.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/types.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/abi.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugins/arg-packets.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/frozen-plugi

Observed results (source statements, including failed attempts):

- `v-nonnull-call-proof-20261011/LITERAL_NULL-contracts.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-nonnull-call-proof-20261011/ZSTD_initStaticDCtx-baseline-types.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-nonnull-call-proof-20261011/LITERAL_NULL-contracts.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-nonnull-call-proof-20261011/candidate-subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/results/v-nonnull-call-proof-20261011/negative-build/LITERAL_NULL.bc -o /workspaces/repository/results/v-nonnull-call-proof-20261011/negative-build/LITERAL_NULL-typed.bc
- `v-nonnull-call-proof-20261011/ZSTD_initStaticDCtx-baseline-types.log`: pointer_result_abi ZSTD_initStaticDCtx
- `v-nonnull-call-proof-20261011/wk-nonnull-rows.json`: [74].admitted=false
- `v-nonnull-call-proof-20261011/wk-nonnull-rows.json`: [74].own_body_admitted=false
- `v-nonnull-call-proof-20261011/wk-nonnull-rows.json`: [74].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,068 regular files and read 325 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-nonnull-call-proof-20261011/source-baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nonnull-call-proof-20261011/source-baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nonnull-call-proof-20261011/source-candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nonnull-call-proof-20261011/source-candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-nonnull-call-proof-20261011.tar.gz.001.csv](v-nonnull-call-proof-20261011.tar.gz.001.csv), [v-nonnull-call-proof-20261011.tar.gz.002.csv](v-nonnull-call-proof-20261011.tar.gz.002.csv), [v-nonnull-call-proof-20261011.tar.gz.003.csv](v-nonnull-call-proof-20261011.tar.gz.003.csv), [v-nonnull-call-proof-20261011.tar.gz.004.csv](v-nonnull-call-proof-20261011.tar.gz.004.csv), [v-nonnull-call-proof-20261011.tar.gz.005.csv](v-nonnull-call-proof-20261011.tar.gz.005.csv), [v-nonnull-call-proof-20261011.tar.gz.006.csv](v-nonnull-call-proof-20261011.tar.gz.006.csv).

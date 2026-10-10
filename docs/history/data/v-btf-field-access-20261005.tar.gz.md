# v-btf-field-access-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-field-access-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 376,410,112 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-btf-field-access-20261005.tar.gz`, including actual
> objects, frozen C++ sources/plugins, load/composition transcripts and raw
> failure comparisons. The cited `cited-ir/reusable-control.bc` and
> `reusable-candidate.bc` preserve the actual codegen inputs for the semantic
> comparison; `prepend.bc` and `ktime.bc` preserve the two field diagnoses.
> Full source IR and images stay outside results. Completed results are
> compressed and owned build outputs removed after archive verification.

Recorded command/input/tool observations:

- `v-btf-field-access-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-field-access-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-field-access-20261005/distinct-scope-trial.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-field-access/product/btf-types.so -passes=ebpfos-btf-types,verify /tmp/btf-registered-import-7eil9swo/erased.bc -o /tmp/btf-registered-import-7eil9swo/typed.bc

Observed results (source statements, including failed attempts):

- `v-btf-field-access-20261005/c775-matching-comparison.json`: raw_compiler_reason_changed[0].before=error: kernel-src/arch/x86/mm/fault.c:757:2: in function __bad_area_nosemaphore void (ptr): 0x64808d86d2a0: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/arch/x86/mm/fault.c:757:2 @[ kernel-src/arch/x86/mm/fault.c:816:3 ] too many arguments
- `v-btf-field-access-20261005/c775-matching-comparison.json`: raw_compiler_reason_changed[0].after=error: kernel-src/arch/x86/mm/fault.c:757:2: in function __bad_area_nosemaphore void (ptr): 0x57550c2d7f60: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/arch/x86/mm/fault.c:757:2 @[ kernel-src/arch/x86/mm/fault.c:816:3 ] too many arguments
- `v-btf-field-access-20261005/c775-matching-comparison.json`: counts.c=610
- `v-btf-field-access-20261005/c775-matching-comparison.json`: counts.accepted=20
- `v-btf-field-access-20261005/c775-matching-comparison.json`: counts.b=46
- `v-btf-field-access-20261005/value-description-census.json`: inc_rlimit_get_ucounts.negative_constant_geps=0
- `v-btf-field-access-20261005/value-description-census.json`: inc_rlimit_get_ucounts.pointer_debug_descriptions=24
- `v-btf-field-access-20261005/value-description-census.json`: inc_rlimit_get_ucounts.unmatched_pointer_descriptions=7

The extract contains 317,163 observation/field/table rows from 3923 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 68,414 regular files and read 35,353 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-btf-field-access-20261005/control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/full/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/full/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/layout-control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/layout-control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/layout-one-candidate/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-field-access-20261005/layout-one-candidate/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

22 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [v-btf-field-access-20261005.tar.gz.001.csv](v-btf-field-access-20261005.tar.gz.001.csv), [v-btf-field-access-20261005.tar.gz.002.csv](v-btf-field-access-20261005.tar.gz.002.csv), [v-btf-field-access-20261005.tar.gz.003.csv](v-btf-field-access-20261005.tar.gz.003.csv), [v-btf-field-access-20261005.tar.gz.004.csv](v-btf-field-access-20261005.tar.gz.004.csv), [v-btf-field-access-20261005.tar.gz.005.csv](v-btf-field-access-20261005.tar.gz.005.csv), [v-btf-field-access-20261005.tar.gz.006.csv](v-btf-field-access-20261005.tar.gz.006.csv), [v-btf-field-access-20261005.tar.gz.007.csv](v-btf-field-access-20261005.tar.gz.007.csv), [v-btf-field-access-20261005.tar.gz.008.csv](v-btf-field-access-20261005.tar.gz.008.csv), [v-btf-field-access-20261005.tar.gz.009.csv](v-btf-field-access-20261005.tar.gz.009.csv), [v-btf-field-access-20261005.tar.gz.010.csv](v-btf-field-access-20261005.tar.gz.010.csv), [v-btf-field-access-20261005.tar.gz.011.csv](v-btf-field-access-20261005.tar.gz.011.csv), [v-btf-field-access-20261005.tar.gz.012.csv](v-btf-field-access-20261005.tar.gz.012.csv), [v-btf-field-access-20261005.tar.gz.013.csv](v-btf-field-access-20261005.tar.gz.013.csv), [v-btf-field-access-20261005.tar.gz.014.csv](v-btf-field-access-20261005.tar.gz.014.csv), [v-btf-field-access-20261005.tar.gz.015.csv](v-btf-field-access-20261005.tar.gz.015.csv), [v-btf-field-access-20261005.tar.gz.016.csv](v-btf-field-access-20261005.tar.gz.016.csv), [v-btf-field-access-20261005.tar.gz.017.csv](v-btf-field-access-20261005.tar.gz.017.csv), [v-btf-field-access-20261005.tar.gz.018.csv](v-btf-field-access-20261005.tar.gz.018.csv), [v-btf-field-access-20261005.tar.gz.019.csv](v-btf-field-access-20261005.tar.gz.019.csv), [v-btf-field-access-20261005.tar.gz.020.csv](v-btf-field-access-20261005.tar.gz.020.csv), [v-btf-field-access-20261005.tar.gz.021.csv](v-btf-field-access-20261005.tar.gz.021.csv), [v-btf-field-access-20261005.tar.gz.022.csv](v-btf-field-access-20261005.tar.gz.022.csv), [v-btf-field-access-20261005.tar.gz.023.csv](v-btf-field-access-20261005.tar.gz.023.csv), [v-btf-field-access-20261005.tar.gz.024.csv](v-btf-field-access-20261005.tar.gz.024.csv), [v-btf-field-access-20261005.tar.gz.025.csv](v-btf-field-access-20261005.tar.gz.025.csv), [v-btf-field-access-20261005.tar.gz.026.csv](v-btf-field-access-20261005.tar.gz.026.csv), [v-btf-field-access-20261005.tar.gz.027.csv](v-btf-field-access-20261005.tar.gz.027.csv), [v-btf-field-access-20261005.tar.gz.028.csv](v-btf-field-access-20261005.tar.gz.028.csv), [v-btf-field-access-20261005.tar.gz.029.csv](v-btf-field-access-20261005.tar.gz.029.csv), [v-btf-field-access-20261005.tar.gz.030.csv](v-btf-field-access-20261005.tar.gz.030.csv), [v-btf-field-access-20261005.tar.gz.031.csv](v-btf-field-access-20261005.tar.gz.031.csv), [v-btf-field-access-20261005.tar.gz.032.csv](v-btf-field-access-20261005.tar.gz.032.csv), [v-btf-field-access-20261005.tar.gz.033.csv](v-btf-field-access-20261005.tar.gz.033.csv), [v-btf-field-access-20261005.tar.gz.034.csv](v-btf-field-access-20261005.tar.gz.034.csv), [v-btf-field-access-20261005.tar.gz.035.csv](v-btf-field-access-20261005.tar.gz.035.csv), [v-btf-field-access-20261005.tar.gz.036.csv](v-btf-field-access-20261005.tar.gz.036.csv), [v-btf-field-access-20261005.tar.gz.037.csv](v-btf-field-access-20261005.tar.gz.037.csv), [v-btf-field-access-20261005.tar.gz.038.csv](v-btf-field-access-20261005.tar.gz.038.csv), [v-btf-field-access-20261005.tar.gz.039.csv](v-btf-field-access-20261005.tar.gz.039.csv), [v-btf-field-access-20261005.tar.gz.040.csv](v-btf-field-access-20261005.tar.gz.040.csv), [v-btf-field-access-20261005.tar.gz.041.csv](v-btf-field-access-20261005.tar.gz.041.csv), [v-btf-field-access-20261005.tar.gz.042.csv](v-btf-field-access-20261005.tar.gz.042.csv), [v-btf-field-access-20261005.tar.gz.043.csv](v-btf-field-access-20261005.tar.gz.043.csv), [v-btf-field-access-20261005.tar.gz.044.csv](v-btf-field-access-20261005.tar.gz.044.csv), [v-btf-field-access-20261005.tar.gz.045.csv](v-btf-field-access-20261005.tar.gz.045.csv), [v-btf-field-access-20261005.tar.gz.046.csv](v-btf-field-access-20261005.tar.gz.046.csv), [v-btf-field-access-20261005.tar.gz.047.csv](v-btf-field-access-20261005.tar.gz.047.csv), [v-btf-field-access-20261005.tar.gz.048.csv](v-btf-field-access-20261005.tar.gz.048.csv).

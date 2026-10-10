# m2-idiom-value-flow-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-idiom-value-flow-20261006.tar.gz`. Run date 2026-10-06 (name); lane M2; stored allocation 1,085,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-native-route-measurements.md](../../../docs/history/m2-busybox-native-route-measurements.md):

> **Idiom census:** read-only C++ LLVM18 pass covers all 1,012 definitions. IDIOMS.md publishes counts, rejected-root sets, allocation sinks and greedy coverage; raw `results/m2-idiom-value-flow-20261006.tar.gz`.

Recorded command/input/tool observations:

- `m2-idiom-value-flow-20261006/compiler-identity.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m2-idiom-value-flow-20261006/IDIOMS.md`: | Idiom | All current roots | Rejected at any build/load stage | Rejected at load |
- `m2-idiom-value-flow-20261006/IDIOMS.md`: | `x64_setup_rt_frame` | codegen/<inline asm>:1:2: error: invalid register/token name | `kernel_field_write`, `native_effect:may_write`, `native_effect:user_copy`, `per_cpu`, `user_copy_candidate` |
- `m2-idiom-value-flow-20261006/IDIOMS.md`: Current canonical cohort: **1012 functions**, `20261006-2d3e88d9f`; LLVM 18.1.3, original matching linked IR. The C++ pass reads IR and preserves all analyses; it emits no code or authority.
- `m2-idiom-value-flow-20261006/IDIOMS.md`: Latest completed KVM oracle: **23 running /1020**, 839 emitted /26 admitted, `5bc8fbaec7119abf94b4d91239f1aa1e0ae0b846`. Its previous-cohort outcomes join **1008/1012** current names; 4 new roots are unmeasured, 12 old roots excluded. This is a name projection across kernel/cohort changes, not a new admission result.
- `m2-idiom-value-flow-20261006/IDIOMS.md`: - Lock acquire/release, IRQ/BH variants, allocation/free, references, RCU and user copies: named API families and LLVM inlined debug scopes. Allocation also uses `allocsize`; pointer-result uses are followed through casts, GEP pointer bases, PHIs and selected values to stores, returns and call arguments. A select condition or GEP index alone does not carry the allocated value. Sinks are observed flows, not proven ownership transfers.
- `m2-idiom-value-flow-20261006/summary.json`: idiom_counts.native_effect:user_copy=40
- `m2-idiom-value-flow-20261006/summary.json`: idiom_counts.user_copy=34
- `m2-idiom-value-flow-20261006/summary.json`: idiom_counts.native_effect:no_memory=6

The extract contains 2,906 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m2-idiom-value-flow-20261006/regression-native.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-idiom-value-flow-20261006.tar.gz.001.csv](m2-idiom-value-flow-20261006.tar.gz.001.csv).

# Integer result description recovery emits scoped original Linux bodies

Recorded from `results/v-core-integer-abi-20261010.tar.gz`. LLVM 18.1.3 targets BPF v3 using canonical `20261006-2d3e88d9f` references and a previously prepared linked module in place. This archive runs scoped host compilation of `inode_set_ctime_current`, `inode_set_ctime_to_ts`, `fill_from_stack` and `bpf_get_inode`, preserving frozen-reader/ABI failures beside current emission. DA reads the archive only and does not access active WK data or canonical payloads.

The [per-function outcomes](v-core-integer-abi-20261010.tar.gz.outcomes.csv) retain aggregate-return/only-small-return failures, current emitted object outcomes and final prototypes. The [scope checks](v-core-integer-abi-20261010.tar.gz.scope-checks.csv) record matching private result layout between separate caller and callee descriptions. Recovering the ordinary callee's integer-result description is necessary: changing only the ABI plugin cannot recover information omitted by the frozen reader. Logical source types remain, while physical integer results use explicit output storage. The pointer-returning caller's barrier can arise from a callee's aggregate result rather than its own visible pointer return.

The [input and tool scope](v-core-integer-abi-20261010.tar.gz.references.csv) identifies the prepared-input selection and referenced frozen tools. The [producer report](../../../experiments/v-verifier/INTEGER-ABI-CORE-20261010.md) distinguishes this scoped emission from its earlier independently published integer-record KVM control, which is not rerun here. The [integer-argument lesson](../../lessons/scalarized-integer-record-arguments.md) and [aggregate-result lesson](../../lessons/native-sret-is-still-an-aggregate-result.md) retain the underlying calling-convention obligations.

Current assessment: this is successful host emission and matching result-layout evidence for the selected originals. Stock admission and Linux execution remain unmeasured, and a concurrent containing WK run is separate evidence. It adds no new memory contract, verifier rule, whole-image result or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

# Bounds from integer-zero and NULL record sentinels

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Expose the first actual i8/i16/i32/i64 zero or NULL terminator of an immutable record walk; retain loads with payload uses | Scoped stock KVM: +1 independent body, `regs_query_register_offset`. Containing WK full-run delta pending | Generic immutable-record control: 4,096 separate native/eBPF KVM pairs, zero differences; both reader exports independently verified |

WK `162136` has zero losses. Its register lookup rejects a pointer-sized read
at offset 352 of a 352-byte constant table. The existing byte-sentinel rule
missed its NULL name field and the load's second use as the next name. The
extension preserves that load and replaces only the termination predicate
with the actual row bound. Unknown/weak addresses, undef/poison, mutable,
volatile/atomic tests, middle starts and non-unit strides supply no bound.
No pointer/write contract, verifier rule or limit changes.

The named Linux body now passes independently; the complete load still
rejects its real `strcmp` callee for an infinite loop (rc −22). Load size is
56→60 slots; total stock work is 312→453 instructions, ending at different
functions. No complete-load or whole-image gain is claimed.

The generic control covers all 24 full-table keys and all six short-table
keys: 340 and 1,312 cases address keys after actual interior terminators.
Host checks: 66 new pairs/13 exclusions and 969 existing record/effect pairs;
zero differences, repeat stable, native-target IR unchanged. LLVM 18.1.3/BPF
v3; stock/native Linux 7.1.8 #10, separate BPF execution image #108. The first
control was unrolled before this pass and queried the wrong BTF name; it
loaded but executed zero BPF cases. Its output is retained separately.

Raw `results/v-record-sentinel-20261010/`, compressed as
`results/v-record-sentinel-20261010.tar.gz`, retains frozen compilers, derived
units/objects, commands and all guest logs. Canonical IR/BTF/images are
referenced in place. Only this affected Linux body received scoped loads;
WK alone measures the image. [Key CSV](RECORD-ZERO-SENTINELS-20261010.csv),
[effective inputs and paired outputs](RECORD-ZERO-SENTINELS-20261010-cases.csv).

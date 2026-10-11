# Bounds for atomic fields in global records

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Bound complete integer atomic RMWs by the actual global allocation; require an already nonnegative index for fields after the prefix | Scoped stock KVM: `x86_del_exclusive` reject→independent admission and successful load. WK containing full-run credit pending | Generic counter exports: 8,192 separate native/eBPF KVM pairs, zero differences; all three counters and 384 distinct results |

The lifted decrement uses a four-byte stride at offset 656 in the 760-byte
`x86_pmu` allocation. Its existing unsigned index allows 26 complete positions
in that allocation. The compiler retains the atomic operation, operand bits,
width, alignment, volatility and ordering. It grants no pointer or field-write
contract. Ordinary stores, pointer reads, partial updates and escaping addresses
remain excluded. Negative indices can validly reach earlier fields, so those
cases remain unchanged unless the index range is already nonnegative.

Same prepared body/frozen WK compiler, only the offset pass replaced: both
arms translate 16 body slots; stock verifier work changes 24 rejected→25
accepted instructions. Latest completed WK `222602` has zero admission losses;
no separate whole-image run. Pointer-model and per-CPU work remain with U.

LLVM 18.1.3/BPF v3; canonical stock KVM for focused admission and the separate
native oracle, image #108 (`7ed994436eae…`) for eBPF execution. Both generic
exports independently verify, with 57 processed instructions. The compiled
writer initializes counters; repeated atomic calls observe old values and
updates. This comparison executes generic counters, not the Linux body, and
does not establish concurrent memory-order behavior. Host diagnostics retain
ordering/volatility/alignment for three atomic orders and pass 98 pairs,
11 supported forms/18 exclusions, repeat stability and native preservation.
Existing array/storage suites pass 909 and 11 pairs.

Raw `results/v-global-record-atomics-20261011/`, compressed as
`results/v-global-record-atomics-20261011.tar.gz`, retains compiler artifacts,
derived units, commands, objects and guest logs; canonical IR/BTF/images are
referenced in place. [Key CSV](GLOBAL-RECORD-ATOMICS-20261011.csv),
[paired outputs](GLOBAL-RECORD-ATOMICS-20261011-cases.csv).

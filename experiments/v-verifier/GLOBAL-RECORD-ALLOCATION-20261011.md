# Bounds from the enclosing global allocation

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Bound complete integer-field reads using the actual enclosing global allocation; recognize integer wrappers with exactly the load width | Scoped stock KVM: `has_managed_zone` reject→independent admission and successful load. WK's next containing full run remains pending | Generic mutable record exports: 8,192 separate native/eBPF KVM pairs, zero differences; all three rows and 384 distinct results |

The allocator reader uses an array-typed GEP into `contig_page_data`.
Its 4,672-byte actual allocation, 1,216-byte stride, 128-byte displacement
and eight-byte load admit four index positions, although the prefix array
declares three rows. Refining to three would change valid LLVM reads into
the allocation's tail. The compiler retains the original volatile load and
refines only its nonwrapping index. Stores, pointer reads, partial/atomic
accesses, escaping addresses and per-CPU storage remain excluded.

The focused before/after check uses the same prepared body and frozen WK
compiler, replacing only the offset pass. Both translate ten body slots;
stock verifier work changes 9 rejected→14 accepted instructions. The initial
leaf-only candidate still rejected because the GEP ends at an integer
wrapper; recognizing its exact size supplies the final result. Both attempts
remain in the raw guest logs. Latest completed WK `222602` has zero admission
losses; held pointer contracts remain unchanged. No separate whole-image run.

LLVM 18.1.3/BPF v3; scoped admission and native oracle use canonical stock
Linux, eBPF execution uses image #108 (`7ed994436eae…`). Both generic exports
independently verify, with 54 processed instructions. The driver builds and
updates its inputs through the compiled writer before each reader call.
The differential subjects are generic exports, not execution of the Linux
allocator body. Host diagnostics pass 36 paired values, including valid
tail and wrapping controls, six supported forms, 16 exclusions, repeat
stability and native-target preservation. Existing array/storage suites pass
909 and 11 pairs respectively.

Raw `results/v-global-record-allocation-20261011/`, compressed as
`results/v-global-record-allocation-20261011.tar.gz`, retains commands,
frozen compiler, derived units, objects and both guest comparisons.
Canonical IR/BTF/images are referenced in place.
[Key CSV](GLOBAL-RECORD-ALLOCATION-20261011.csv),
[paired outputs](GLOBAL-RECORD-ALLOCATION-20261011-cases.csv).

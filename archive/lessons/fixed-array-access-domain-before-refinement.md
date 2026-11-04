# A fixed-array index refinement needs the actual access domain

An allocated array's extent can justify refining the index of a defined, full-cell access, but it cannot justify changing an escaping pointer, a partial access or arithmetic that wraps back into the allocation. A compiler that treats every declared extent as permission to mask an index can change valid Linux behavior before the verifier sees it. The distinction is explicit in the [fixed-array rule and controls](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

## What happened

On 2026-10-10, [2ef57894](https://github.com/eunomia-bpf/ebpfos/commit/2ef57894) added a C++ LLVM rule for direct scalar-cell accesses to actual initialized fixed globals. It requires an `inbounds` GEP or a nonwrapping signed scale, follows only supported pointer PHIs/selects to full-cell loads/stores, and inserts an unsigned remainder of the allocated extent. Weak/external extents, pointer escapes, further arithmetic, atomic and per-CPU storage stay excluded. [Implementation](../../tools/componentizer/idioms/fixed_global_array_indices.h).

The [analysis and CSV](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md) retain five supported host functions, fifteen exclusions, repeat stability and 100 comparisons, including forty wrapping accesses. Scoped Linux compilation bounded three GEPs in `open_softirq` and `amd_pmu_addr_offset`; both already compiled. Four fixture exports independently verified with 480 processed instructions. Separate native and BPF KVM guests produced 4,096 matching pairs across six output words, including installed slots and both updated caches. LLVM was 18.1.3/BPF v3; verifier rules and budgets stayed stock. Raw is `results/v-array-offsets-20261010/`, archived as `results/v-array-offsets-20261010.tar.gz`. Linux admission and WK's changed-rule delta remained pending at this source cut. These are fixture comparisons, not execution of those Linux bodies. [Report scope](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

## Root cause

The [complete-field follow-up/CSVs](../../experiments/v-verifier/RECORD-FIELD-BOUNDS-20261011.md)
recurs in `set_emergency_nmi_handler`: the four-row allocation is known,
but the earlier field rule excludes its callback load/store. The same complete
field access establishes the row domain independently of the payload's type.
Refining only the index leaves the original pointer values, accesses and
barrier intact; the existing code-value ABI still supplies the physical
representation. Scoped stock KVM admits the body with its original 13 slots.
Partial/escaping/wrapping/atomic fields remain excluded. This supplies no
memory, write or invocation contract; WK's full-run credit remains pending.

The [selected-allocation follow-up/CSVs](../../experiments/v-verifier/SELECTED-ALLOCATIONS-20261011.md)
recurs after LLVM moves a PHI/select before the GEP. The existing bounds cover
individual globals, but miss `processor_validated_ids_update`'s final choice
between two equal integer arrays. Recovering the identical actual allocation
extent preserves the source choice and original stores; taking a minimum
would redirect valid larger-array cells. LLVM also simplifies the generic
C control's selected base to a scalar-cell GEP, so both spellings use the
same extent analysis. Final stock KVM admits the selected Linux body, and
8,192 generic native/eBPF pairs match all eight cells in both arrays. Unequal
extents, cycles, unknown/NULL bases and wrapping scales remain excluded;
no new pointer/write contract or whole-image credit is claimed.

The [global atomic-field check and CSVs](../../experiments/v-verifier/GLOBAL-RECORD-ATOMICS-20261011.md)
extend the same allocation argument to complete integer RMWs without
changing the operation or its ordering. A field after the prefix needs an
extra source fact: negative indices can reach valid earlier fields. The
controls retain those negative-index reads and refine only an already
nonnegative range. `x86_del_exclusive` independently admits in scoped stock
KVM; 8,192 separate generic native/eBPF pairs match. Three atomic-order host
controls preserve width, volatility and alignment. Concurrent ordering and
WK whole-image gains remain unmeasured.

The [2026-10-11 enclosing-record check and CSVs](../../experiments/v-verifier/GLOBAL-RECORD-ALLOCATION-20261011.md)
expose another distinction: `has_managed_zone` addresses a three-row array
view at the start of a larger global record. The actual allocation allows
four complete reads at the measured stride/displacement. Masking to the
declared three rows would redirect a valid LLVM tail read. The first
leaf-only candidate also missed an `atomic64_t` wrapper even though the
executed operation is a non-atomic volatile integer load. Use the actual
allocation and complete load width, accepting wrappers only with that exact
size. Scoped stock admission succeeds; 8,192 separate generic native/eBPF
KVM pairs match. Tail and modular-address host controls pass; WK whole-image
credit remains pending.

The [bitmap-row follow-up/CSVs](../../experiments/v-verifier/BITMAP-ROW-BOUNDS-20261011.md)
recurs with a dynamic within-row word offset and a later real callee. A
source-bounded scalar load establishes the original row's allocation domain
only on executions that reach it; it must dominate every call using that
row. Calls before the load and loads on only one incoming path remain
excluded. GEP also sign-extends narrow child indices: an unsigned bound
larger than their signed positive half would permit negative offsets into
another row. The controls retain those cross-row reads unchanged, along
with dense-prefix tail cells. Scoped stock KVM independently verifies
`topology_get_logical_id`; its real callee still exceeds the work limit.
8,192 generic native/eBPF pairs match; WK credit remains pending.

The same obstruction remained for exact integer fields of larger records.
The [record-array extension/CSV](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md)
retains a 128-row, 72-byte-stride source allocation: both IO-APIC readers
reproduce the old negative-offset rejection and independently pass the scoped
stock KVM check after index refinement. Constant member displacement and full
field width establish the same defined row domain, even when other fields
are pointers. Those pointer fields and all record stores remain excluded.
Eight supported host functions, 22 exclusions and 151 paired values pass;
4,096 separate native/eBPF KVM pairs match. Whole-image credit remains pending.

The actual allocation and executed access determine the defined index domain. A non-`inbounds` wide index can wrap to a valid cell; replacing it with a remainder of the array length need not preserve that address. An escaping pointer has no immediate full-cell access establishing the same domain. This is the rule's semantic argument, rather than an observed published wrong-code incident. The wrapping controls deliberately exercise this distinction. [Compiler conditions and test](../../tools/componentizer/idioms/fixed_global_array_indices.h), [controls](../../tools/componentizer/idioms/test_fixed_global_array_indices.py).

## Options and trade-offs

Leaving indices unchanged preserves source behavior with little compiler work but retains unbounded offsets that stock checking may reject. Masking every declared array index is easy and offers an apparent range, but can change defined wrapping accesses and does not establish pointer lifetime or field authority. Adding runtime fallback would change the approved admission model. [Design P3/P4](../../docs/design.md).

The chosen narrow refinement requires more use-chain and arithmetic analysis, preserves memory operations and ordering for its supported defined accesses, and gives the verifier a bounded index without new authority. It excludes useful harder cases until their source argument exists. Remainder computation may cost instructions, particularly for non-power-of-two extents; this report measured neither runtime cost nor a whole-image gain. Extending the rule to escapes or partial accesses would require a separate semantic argument and controls, not a wider pattern match. [Rule and measured limits](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

The later record-field option refines only the actual row index and leaves
the direct complete integer load intact. Constant member displacement and
width must fit wholly inside the source row; pointer fields, record stores,
partial reads, atomics, escaping addresses and dynamic subfields stay
unsupported. This admits both scoped IO-APIC readers without granting their
neighboring pointer fields a contract. Whole-record scalarization would add
unneeded operations and authority questions; rejecting all larger records
would retain these measured offset failures. The added offset/use analysis
fits the same defined-access argument, with zero new verifier semantics and
no measured runtime cost. [2026-10-10 implementation](https://github.com/eunomia-bpf/ebpfos/commit/2601114b9ea67031a39caf2b380e64d5972374bd),
[paired loads and exclusions](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.csv).

## Decision and rule location

For the 2026-10-10 scalar-storage instance, [5f221e8d](https://github.com/eunomia-bpf/ebpfos/commit/5f221e8d773d16971e42d443d72db404e5868c7f)
recovers integer cells from the exact linked allocation before applying the
existing refinement. Requiring an actual array type is simpler but missed
Linux's single-word and nested bitmaps. Treating any cast as a larger array
would invent capacity; the selected recursive layout check requires matching
integer leaves, contiguous offsets and the complete allocation extent.
Full-cell source loads and supported RMW ordering remain intact, while mixed
or padded storage, partial accesses, wrapping/escaping addresses and CPU
storage retain their barriers. This adds generic compiler analysis without
new pointer/write authority or a verifier change. `test_taint` shrinks 17→12
translated slots, with 11 rejected→10 accepted processed instructions; these
are scoped code/work results, with runtime cost unmeasured. Its 8,192 actual
Linux pairs cover all 64 bit positions and 121 word patterns, each position
both zero and one. `dirty_sched_domain_sysctl` retains its separate atomic
call rejection. [Analysis and both CSVs](../../experiments/v-verifier/SCALAR-STORAGE-BOUNDS-20261010.md)
keep these subjects separate from WK's pending containing-run delta.

The 2026-10-10 [75a6a58f](https://github.com/eunomia-bpf/ebpfos/commit/75a6a58fd2b94b2d9b5cded6b7d3729f84b20378)
[loop-array extension and CSV](../../experiments/v-verifier/LOOP-ARRAY-BOUNDS-20261010.md)
add LLVM ScalarEvolution's signed index range when KnownBits cannot establish
nonwrapping scaling. All ranges are queried before changing the IR. Bounding
the IRQ-table addresses alone still hit the stock 8,193-jump diagnostic.
A zero-based, unit-step loop can also limit its existing exit count to an
actual allocation when a complete integer load must execute in its header
before any explicit or implicit exit. Equality exits become unsigned range
tests; an entered equality loop with count zero retains its entire defined
early-exit prefix by choosing the array extent. Existing ordered exits retain
their zero-count behavior. Conditional entry blocks need the unique loop
predecessor, rather than LLVM's more restrictive single-successor preheader.

The same controls retain an early exit before the read and a potentially
nonreturning call before it: neither supplies this count argument. Full-width
wrapping indices remain excluded. Six loop-count controls and 441 host pairs
pass, including zero counts and defined early exits with over-large counts.
The actual prepared `find_irq_entry` independently verifies and loads in
canonical stock KVM; the generic four-export control produces 4,096 equal
pairs in separate native/BPF guests. These are distinct subjects; WK's
containing whole-image delta remains pending. Initial extraction before
whole-image argument projection, a mistaken prepared ID and unsigned-latch
omissions remain in the cited archive rather than being counted as gains.

The loaded actual body processes 41,514 instructions and translates 38.
The separate four-export fixture verifies with 461 processed instructions;
its 4,096 pairs include 2,048 defined `INT_MAX` early exits and 18 return
values. Both earlier generic attempts missing unsigned-latch lowering execute
zero BPF cases. Enlarging a saturated diagnostic log buffer to 32 MiB changes
neither the identical final object nor stock budgets or WK's loader.
[Separate subjects and failed attempts](../../experiments/v-verifier/LOOP-ARRAY-BOUNDS-20261010.csv).

The implementation lives in [fixed_global_array_indices.h](../../tools/componentizer/idioms/fixed_global_array_indices.h), invoked by the constant-pointer-offset pass. [Design Compilation and Verification](../../docs/design.md) owns faithful generic lowering; [implementation.md](../../docs/implementation.md) requires WK admission evidence before crediting progress. This scalar index rule does not resolve held pointer-provenance or write-authority contracts. [Published boundary](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

The [bitfield check and CSV](../../experiments/v-verifier/BITFIELD-ARRAY-CHECK-20261010.md)
confirm that the existing record rule also covers packed bitfield getters:
their actual LLVM access is a complete byte load followed by masks or shifts.
Three prepared Linux keyboard readers reproduce unbounded-offset failures
with the frozen WK compiler and independently load with the current rule.
No bitfield is repacked and no compiler rule was added in this check.
The extended generic control matches 4,096 separate native/eBPF KVM pairs,
covering every three-bit mode and both observed flag values. Those scoped
admissions remain separate from WK's pending whole-image delta.

## Notice it early

The [scalar-storage extension/CSVs](../../experiments/v-verifier/SCALAR-STORAGE-BOUNDS-20261010.md)
retains a further instance: the lifted bit test in `test_taint` indexes a
single `i64` global, and `cpuidle_governor_latency_req` indexes nested bitmap
storage. Array spelling alone missed both actual one-word allocations.
Checking every integer leaf, record offset and complete allocation extent
recovers the existing full-cell access domain without pointer or write
authority. Both independently admit in scoped stock KVM; the actual
`test_taint` body matches 8,192 separate native/eBPF cases across all 64 bit
positions. A lowered atomic call in `dirty_sched_domain_sysctl` remains
unchanged and rejected. Host controls retain mixed/padded layouts, wrapping
indices, escapes, partial loads and per-CPU exclusions. WK credit is pending;
raw is `results/v-scalar-storage-20261010.tar.gz`.

The [scalarized-row follow-up/CSV](../../experiments/v-verifier/SCALARIZED-ARRAY-ROWS-20261010.md)
retains `idt_setup_from_table`'s row-typed GEP followed by six constant-offset
integer stores. The earlier rule matched only an array-typed GEP with a
direct field load. Checking the complete integer-only row's use graph fixes
that lost bound; complete scalar-cell RMWs fix the subsequent bitmap bound
without changing their operations or ordering. The final stock check still
rejects the input pointer's second 24-byte record: two fixed offsets do not
establish the input array's extent. Scoped Linux admissions remain zero.
Eleven generic exports independently verify; 4,096 separate native/eBPF KVM
pairs match all six words. Host controls retain wrapping record accesses,
escapes, crossing/dynamic offsets and per-CPU exclusions. Raw:
`results/v-offset-next-20261010.tar.gz`. The first generic driver selected its
entry instead of a named global and executed zero BPF cases; the corrected
export name and both attempts are retained. WK's containing delta is pending.

Check the actual initialized allocation, cell width, every pointer use and scaling overflow before inserting a bound. Retain wrapping, escaping, partial, atomic and per-CPU negatives alongside a non-power-of-two positive. Verify emitted IR after optimization and a repeated pass, then inspect the named stock rejection separately from fixture agreement. These checks caught real control and repeat-pass failures in the cited report; wider coverage remains proposed. [Controls and failures](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

For a record, retain the original stride, constant subfield and exact load
type through optimization; reject every other use rather than refining an
escaping address. Select canonical functions by the original inventory and
inspect the emitted BTF name before claiming a comparison: this run first
extracted two unrelated prepared IDs, then loaded a fixture with zero BPF
cases because its runner requested the source name. Both mistakes remain
retained, separately from the corrected scoped admissions and 4,096 pairs.
[Selection coordinates](instruction-coordinate-domains.md), [global attribution](global-verification-attribution.md),
[original and corrected diagnostics](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md).

## Related lessons

The [combined-record follow-up/CSVs](../../experiments/v-verifier/COMBINED-RECORD-INDICES-20261010.md)
recurs in `ntp_clear` and `ntp_adjtimex`: LLVM places the row index and member
index in one GEP, while the integer-row rule expected separate addresses.
Recovering one scaled row term plus a constant within-row displacement fixes
both scoped stock loads. WK `20261010T222602Z` also records both as named
admission and closure gains; the shared run has no admission losses.
The generic control matches 8,192 separate native/eBPF KVM pairs. Its first
ordinary-C version let LLVM SLP combine two stores into a vector, outside the
scalar rule; that load rejected and executed zero BPF cases. Explicit volatile
scalar accesses exercise the intended rule, and a vector-store exclusion
retains that boundary. A later interrupted comparison and an initial host
expectation polluted by earlier fixture writes remain in the raw archive;
neither is counted as a completed comparison. Raw:
`results/v-combined-record-indices-20261010.tar.gz`.

[Known bits versus intervals](known-bits-remainder-interval.md), [callee bounds before masking](callee-return-bounds-before-masking.md), [checked address reassociation](checked-sum-address-reassociation.md), [source-width index flow](truncated-index-check-copy.md).

The October 14 [prefix-parser prototype/CSVs](../../experiments/proto/archive/loops/bug-prefix-verified-steps/README.md) repeats the conditional-entry trap during region extraction. handle_bug has one outside loop predecessor, but its other successor rejects the address, so getLoopPreheader() returns NULL. The first preparation stops before KVM; getLoopPredecessor() maps the existing PHI edge without changing the guard or loop. The repaired region matches1,108 original calls/2,216 compiled comparisons in separate KVM, with one merged-latch cut and80 bytes of state. Raw `results/proto-bug-prefix-20261014-01/` and `-02/` retain failure and result; full parent/guard/context behavior remains unexecuted. Use the entry-edge property the transformation actually needs, without assuming canonical loop normalization.


The [October19 fixed-native-object entry check/CSVs](../../experiments/v-verifier/ENTRY-RECORD-BOUNDS-20261019/analysis.md) catches another sizeof trap before publication: `ident_pmd_init` receives a record pointer that denotes a valid array,so sizeof(pmd_t) cannot bound the argument. That unrestricted candidate is withdrawn before verification,linking or execution. The final generic rule requires an existing bpf_kfunc fixed-object boundary,exact native/source layout and a closed numeric use graph;ordinary record arrays,sized arrays,trailing arrays and pointer/qualified storage stay excluded. It adds a real unsigned bound before the access,with the existing terminal trap rather than an assumed range or index rewrite. Across all65 oversized entry views,two cpumask bodies link with1088 observed compiled calls and native-equal public-API observations;56 admissions retain and0 are lost. Each changed body has one check and23→26 load instructions;cycles and WK full-run compiler gain remain unmeasured.

# Source inventories did not establish exclusive ownership

A field census can identify observed writes without proving that no other alias, callback or source path accesses the object. Unsupported metadata cannot be silently treated as absent.

## What happened

The [M3 discovery archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md) records interior array aliases, empty members versus unknown size, folded source-type ambiguities and a null debug location crash whose partial inventory was discarded. The [kfifo lifecycle archive](../history/toolchain-before-end-state/kfifo-lifecycle/README.md) records a parser emitting a plan after skipping the fifth `void *data` member. The 2026-10-05 [M3 port archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md) rejects stale ownership layout versions.

The [2026-10-02 descriptor-binding controls](../history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md) expose missing facts separately. A type-compatible `data→source` relation loaded but left the actual queue byte unchanged; swapping counter mappings loaded but updated the wrong counter; mapping two request slots to key zero loaded but left slot one uninitialized. Positive bindings, explicit missing-relation failures and interleaved two-object controls are retained in `results/kfifo-binding-{source,x86-v3-swapped,x86-v3-alias}-20261002/` (the alias retry is `...-20261002b/`). DWARF supplied offsets and shapes; pointer relationship, semantic field correspondence and object identity were supplied by the experiment. These controls cannot be counted as automatic inference. [Member-capacity controls](array-member-bounds-versus-allocation.md) additionally show why a compatible pointer field does not establish its target extent.

The [2026-07-28 source-accounting review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) found deployed sources omitted and operation ownership inferred with an unrestricted regex. It read the actual module Makefile, configured FUSE source set and explicit registered VFS tables, separating six Wrapfs sources/34 slots from fifteen configured FUSE sources/83 slots. These were descriptive counts, not LOC, safety or performance scores. This earlier correction illustrates why an inventory must follow the actual configured declarations and consumers.

The 2026-10-10 [read-only local-address merge](read-only-merge-local-effects.md) correction distinguishes excluding observed local data effects from proving exclusive access to the public APIC key. Its two corrected local stores grant no ownership fact for foreign addresses.

The [October 4 exact-forwarding record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m3-components/README.md) demonstrates a concrete false ownership observation: forwarding through a may-alias slot or across a possible modification treated an unproved reload as an exact field address. Requiring AA must-alias and stopping at possible writes/atomics/intrinsics removed 17 unsupported exact-access records and six read-version entries, with no component/import/BusyBox count gain. Raw `results/m3-exact-forwarding-20261004/`. Tracking every compatible reload is cheaper but unsound; conservative exact forwarding preserves source accesses at lower coverage and more alias-analysis work. Probe may-alias, intervening write and atomic cases before converting observations into authority.

The [October 5 C++ port report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m3-components/CPP-PORT.md), [f40058bb](https://github.com/eunomia-bpf/ebpfos/commit/f40058bb), also found a typedef around an ops-table pointer reduced an exact typed registration store to writer overlap. Traversing libbpf modifiers/typedefs repaired the fixture’s basis, while the full canonical manifest stayed byte-identical. Raw `results/m3-pointer-alias-20261005/`. [7cd1f45c](https://github.com/eunomia-bpf/ebpfos/commit/7cd1f45c) separately reproduced a stale ownership type version still emitting one field declaration; validating the actual full layout made that stale fixture emit zero, with matching canonical rows unchanged. Raw: `results/m3-field-version-20261005/`. Member ID/name/span alone misses a change elsewhere in a record. Conservatively rejecting ambiguous versions costs descriptive coverage; traversing real aliases and complete layout hashes costs modest analysis and preserves Linux type identity. Neither repair proves exclusivity or runtime safety.

The [U ownership boundary](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/u-imports/FIELD-OWNERSHIP-BOUNDARY.md) records an actual authority mistake: its generator copied single_source_candidate fields into numeric loader declarations. Keeping all 48 candidates review-only and requiring an explicitly owned, source/version/BTF-matching row changed programs with declarations from 22 to zero. Raw `results/u-field-owned-20261005/`; this did not change the earlier guest result because that recipe supplied no ownership table. Installing a union of candidate fields would grant unrelated components writes; requiring actual ownership evidence limits coverage but fits today’s source-exact authority. Test candidate and owned rows separately, and remember that manually changing a fixture label is not proof of ownership.

On October 5 at 00:09 UTC, [a2709c0a](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) extended the BTF offset join to fixed-array element boundaries. Its [whole field-recovery report](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery) records 21 recovered offset matches and six formerly unique matches returned to ambiguity, taking resolved offsets 100→115 and unresolved offsets 240→221. Element observations merged into containing array fields: ownership rows moved 8,941→8,921, with 5,798 candidates, 2,275 ambiguous and 848 without writers. Component/import/BusyBox counts and type hashes were unchanged. Raw: `results/m3-array-field-20261005/`. These are static join corrections, with no new compilation, stock admission or composition. The separate [overlapping named-member lesson](overlapping-btf-member-ownership.md) records the later range-based ownership repair.

On October 4 at 10:17 UTC, [8fdbf734](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) separated direct table stores and global bindings from call-argument uses. Its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/STATUS.md) records five prior BusyBox assignments supported only by uncertain table references: assigned functions 570→565 of 1,031, associated tables 633→435, with 520 table definitions lacking observed binding. Raw: results/m3-component-discovery-20261004/binding-refinement.json. This is static evidence refinement, not an executed replacement or a compilation/admission loss. The later [compiler-retention problem](compiler-retention-versus-runtime-registration.md) concerns a different kind of non-runtime reference.

The SC [source-effect prerequisite check](../../experiments/sc-static-calls/effect-prerequisites.md)
found that WK `035509` already runs assembly lifting before target discovery,
but `__switch_to_asm` remains unavailable on an unbound RSP input, blocking
8,639 closures. Earlier retained discovery records its unknown write effect
in `__schedule`. Known callback stores cannot close escaped fields while
such effects remain unavailable; omitting an uncompiled writer would supply
unsupported exclusivity. The adjacent CSV cites existing compressed reports;
no new compiler, stock admission or KVM run is claimed.

## Root cause

Inference: incomplete observation was at risk of becoming a negative fact or authority grant. Layout identity also did not prove synchronization or lifetime.

The [array-join source](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) previously indexed named member starts without representing interior fixed-array element boundaries. Inference: a missing array candidate could make a competing scalar/anonymous member look uniquely matched, as well as leaving genuine array accesses unnamed. Neither an exact numeric offset nor a smaller unresolved count establishes exclusive ownership.

The [initial selection source](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) had put all table_use records into registrars, allowing a call-argument reference to participate as a registration store. Inference: passing a table to a function was taken as evidence that the function installed it; without the callee's effect and destination that is an unsupported conclusion.

## Options and trade-offs

Heuristic censuses are cheap for prioritization but cannot certify completeness. Conservative ambiguity/unknown states reduce apparent coverage but preserve honest proof obligations. Full source/BTF alias and layout-user analysis costs effort and supports source-exact write authority under P3/P4/P5. Runtime checks or copied objects do not recover the missing static ownership proof; no census alone establishes performance.

Enumerating every array element is straightforward but expands analysis with array length. The [chosen join](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery) represented fixed start/extent/stride, retained every matching member, and excluded flexible extents, unknown pointer strides, one-past offsets and between-element positions. Typedefs, nested arrays and anonymous aggregates were supported without guessing the host ABI. This costs type/offset analysis while preserving Linux's declared field structure. Naming the containing array does not authorize arbitrary scalar stores through it or establish pointer authority under stock checking. Today's [source-exact function writes](../design.md) still need actual access size, alias and lifetime facts; no runtime speed or admission gain was measured.

Counting every table use maximizes descriptive coverage at low effort, while requiring a direct store or ordinary global binding retains actual observed destinations but misses registrations hidden behind calls. Following the real registration callee and source effects can recover those at more compiler-analysis effort. The [historical refinement](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/README.md) kept call-argument references separately rather than deleting them. A BTF-compatible argument and stock-admitted caller do not establish the callee's registration effect, exclusive field ownership or lifetime. Today's [source-exact component ownership](../design.md) still requires those facts; no runtime speed was measured.

## Decision and rule location

[Design function/type safety](../design.md) computes source writes and layout users; idiom candidate inventories remain observations under [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md).

The [historical join](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) recovered fixed array boundaries but kept competing names ambiguous and full array types in field rows. [Design Components, data and versions](../design.md) owns actual source writes and shared layout use. The Python analysis is historical evidence; current implementation belongs in the C++ compiler.

The [historical inventory](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) retained uncertain call references as separate evidence and withheld unsupported assignments. [Design Components, data and versions](../design.md) owns actual field writes and typed exports; this descriptive Python analysis is historical evidence, with current product analysis in C++.

## Notice it early

Include unsupported members, empty/unknown extents, unions, dynamic arrays and aliases in controls. Preserve unresolved views explicitly.

Place a scalar alias at an interior array element, and test typedef/nested arrays, anonymous members, unknown pointer width, flexible extent, one-past and between-element offsets. Compare the complete matching-name set rather than taking the first member. Keep merged field-row counts separate from the number of observed accesses and admitted functions. [Original host controls and canonical join](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery).

Pass the same ops table once to a function that merely inspects it and once to a real registrar. Inspect the callee's stores and actual object destination before deriving registration from either call. Compare uncertain references, binding sites and actual owners as distinct observations. [Whole binding-refinement record](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/STATUS.md).

## Related lessons

[function type safety units](function-type-safety-units.md), [typed memory model](typed-memory-model.md), [stale pointee layouts](stale-pointee-layouts.md).

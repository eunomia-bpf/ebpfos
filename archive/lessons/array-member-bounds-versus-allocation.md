# Array views and masks did not establish allocation bounds

An array view, LLVM’s inbounds flag, or a masked index does not establish the required relation to the actual allocation. A count and base pointer stored in one record do not prove the pointed-to array has that many elements. Treating these facts as complete bounds can redirect Linux accesses or hide writes into adjacent callable storage. [September origin](https://github.com/eunomia-bpf/ebpfos/commit/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90), [later array repair](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96).

## What happened

The [October18 complete-global pointer check/CSVs](../archive/experiments/u-imports/record-pointer-choices-20261018/analysis.md) selects actual reads across the complete mutable record allocation, including trailing fields, signed offsets and wrapped full-width indices. A declared pointer-array prefix does not cut off the rest of the object. All19 saved scheduler offset functions are measured together:4 advance,0 admit,0 regress;all33 broader authority pairs remain identical.24 host shapes/185 comparisons and2,048 separate-native/BPF KVM records retain NULL and tail observations. This is a restricted constant-address lowering, not a general dynamic bound, stored-field lifetime proof or accepted hint.

The [October 13 selected-record ABI/CSV](../../experiments/v-verifier/INDEXED-RECORD-ARGUMENTS-20261013.md)
keeps the original index calculation at each closed private call, rather than
assuming the record's size bounds an array index. The callee receives one
source-sized record; the actual caller still proves that selected extent.
A one-past 24-byte stack object rejects at ten instructions with
`invalid read from stack R1 off=0 size=24`; the 2,048 valid native pairs match.
An interface with only conditional access or earlier effects refuses to preserve entry/fault order.
Prepared allocator IR uses `%struct.real_mode_header` for this 32-byte layout,
while the source argument describes the allocator record. LLVM type spelling
is not object identity; preserve the actual GEP layout and source descriptor.

An earlier instance appears on 2026-09-03 in [149b0cfd](https://github.com/eunomia-bpf/ebpfos/commit/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90). C++ recognized a struct-element GEP indexed by an i64 AND with the inverted all-ones shift mask; the shift count came from a 32-bit load and the base from a pointer load. Both field addresses had to derive from the same parameter through constant GEPs, at distinct offsets. The element size came from LLVM's GEP source type. The record was named `same-object-power-of-two-masked-pointer-index`, but the recognizer recorded neither a valid shift-count range nor a relation between the count and the pointed-to allocation's capacity/lifetime. This is inspection of the complete matcher, not a new failing execution. [Whole C++ matcher](https://github.com/eunomia-bpf/ebpfos/blob/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90/tools/component-gen/ebpfos_pointer_provenance_pass.cpp).

The Python consumer recovered the root-parameter and loaded-pointer lineage, matched a dominating surviving multiply by the recorded element size before pointer addition, then replaced that multiplication with an immediate zero. It required future native pointer-load and exact index restoration in metadata. Its authored fixture uses 24-byte elements and checks the zero substitution, wrong count width and an unmatched base-field offset; the constructed seven-instruction body contains no count load or source mask calculation. Thus those checks establish the chosen encoding and field match, not the real count-to-capacity relation. The inspected four-file patch names no dedicated KVM run or Linux completion comparison. [Whole consumer](https://github.com/eunomia-bpf/ebpfos/blob/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90/tools/component-gen/target_upstream_jit_request.py), [whole controls](https://github.com/eunomia-bpf/ebpfos/blob/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90/tests/target-upstream-jit-request/test_pointer_provenance.py).

On 2026-09-24 at 21:29 UTC [accc56f5](https://github.com/eunomia-bpf/ebpfos/commit/accc56f5296c48b3e1710c39403a157eff5a480f) introduced the broader mask. Its body attributes the motivation to the D6FD four-vCPU log: instruction 47119 loads from a 4,096-byte map after an initially zero value was stored, reloaded as an unknown u32, shifted left three and added to the map pointer. That is a recorded loss of scalar range across memory, not evidence that the source index was proved by `inbounds`. The patch required a power-of-two array extent, zero outer index and dynamic integer element index, but checked neither the actual allocation nor whether the derived pointer escaped. Its comment incorrectly asserted that an index at the end made every such GEP poison. This is direct inspection of the complete patch; the quoted rejection is attributed to its commit body, which names no results directory.

That body reports 16 transformed sites in a 137k-instruction closure, unchanged sidecar relations and unchanged image counts (`canonical=417`, `sections=71`, `symbols=72185`, `relocations=100071`). It records host pass/build observations, with no post-repair stock verdict or Linux differential result. Equal inventories cannot establish equal addresses or behavior. The narrowing below was committed at 21:55 UTC, 26 minutes later; the preceding assertion should not be carried forward as an LLVM fact. [Initial claim and source](https://github.com/eunomia-bpf/ebpfos/commit/accc56f5296c48b3e1710c39403a157eff5a480f), [correction](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96).

On 2026-09-24 [ab7a50ea](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96) corrected an earlier C++ lowering that treated an `inbounds` array GEP as proof of the element index. The patch explained one-past pointers and accesses into larger allocations, then narrowed index masking to a power-of-two global-array GEP whose uses were direct loads. Its committed IR fixture expected one changed load while retaining a returned one-past pointer, a parameter-rooted allocation and a three-element array. These are source/host controls; the commit gives no new KVM admission or native differential result. The narrowing is not a universal soundness proof: the [whole historical function](https://github.com/eunomia-bpf/ebpfos/blob/ab7a50eaefc2a74612af7d57e004f6c0a3126f96/tools/component-gen/ebpfos_pointer_provenance_pass.cpp) derives the extent from the GEP source type and checks that the base is a global, without comparing that type with the global's actual allocation. Inference: the stated complete-allocation premise still needs independent evidence; a larger global indexed through a smaller GEP array type is an available unexecuted control.

The whole [September 24 fixture](https://github.com/eunomia-bpf/ebpfos/blob/ab7a50eaefc2a74612af7d57e004f6c0a3126f96/tests/llvm-guarded-pointer-integer/test_fixed_global_array_bounds.py) compiles a small driver with clang++-18/LLVM 18, calls the actual C++ transformation and checks printed IR and a changed-site count of one. Its transformed direct-global load deliberately uses a GEP without `inbounds`; the correction removes that requirement. It preserves the one-past returned pointer, parameter-based allocation and non-power-of-two extent. These authored assertions do not execute a Linux load, establish a global's true capacity for every GEP source type, or show a passing host invocation in the commit. No KVM admission gain follows from their expected count.

On 2026-10-10 [ee0b236f](https://github.com/eunomia-bpf/ebpfos/commit/ee0b236f) retained a C++ SC control whose variable native-array GEP classified a write as data with an empty callback domain even when it reached the adjacent callback. Requiring source index facts refuses the unbounded classification while retaining bounded cases. Nine exclusions in three core allocator writers reopen; all 587 pointer-value rows are unchanged. Evidence: `results/sc-array-index-effects-20261010.tar.gz`, `baseline-control.json`, `final-control.json`, `checks.json`, and [source controls](../../tools/componentizer/static_calls/test_object_types.cpp). This is host analysis evidence, with no KVM execution or admission gain.

An earlier concrete control appears in the [2026-10-02 kfifo binding record](../history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md). A descriptor advertised 16 bytes while its map member held eight followed by a guard. The stock-loaded one-byte writer reached the guard on its ninth write. A two-byte-element variant similarly crossed `data[16]` when the descriptor required 32 bytes. Both accesses remained inside the map allocation. An explicit accurate byte-capacity relation rejected the short target; layout information alone did not infer that relation. Raw: `results/kfifo-binding-x86-v4-short-20261002/`, `results/kfifo-binding-x86-v6-wide-short-20261002/`. This was hand-specified experimental binding, not automatic source ownership. The same member-versus-allocation distinction later affected callback analysis.

## Root cause

The separate [NULL-store span lesson](null-store-does-not-resolve-callback-span.md)
records the October 10 tracepoint source check: NULL supplies the value,
not the unresolved destination span. No closed target set or admission follows.

The two fields share a containing record, while the loaded pointer names a separate object whose extent needs its own source contract. A valid mask can bound an integer index without proving that enough elements exist at that pointer. Inference: the historical relation name and exact descriptor fields were stronger than the recovered allocation evidence; selecting element zero for verification removed the dynamic access rather than establishing it. The mask matcher also searched both shift operands for minus one although SHL is ordered; operand identity and valid shift semantics require separate inspection. No defined failing source execution or unsafe admission is inferred from that syntactic omission. [Actual recovered facts and projection](https://github.com/eunomia-bpf/ebpfos/commit/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90).

Inbounds constrains the allocated object rather than supplying the subarray’s index range. Narrow indices also sign-extend for GEP addressing; an unsigned-looking bit pattern cannot justify a nonnegative effective offset.

## Options and trade-offs

Recovering the real allocation, source count invariant, element scale, valid shift range, lifetime and mutation conditions costs interprocedural/object analysis but preserves the original Linux address. Keeping the actual mask in emitted code can give the stock verifier a useful scalar range while leaving pointer authority and capacity unresolved. Replacing the scale with zero cheaply makes the request's address simpler and checks only an element-zero subject; a metadata promise to restore the dynamic index cannot extend that verdict. Arbitrary new clamping changes source behavior. These choices have no measured speedup in the September patch and must fit today's C++ lowering and unchanged stock verification. [Historical choices](https://github.com/eunomia-bpf/ebpfos/commit/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90), [design P2–P4 and Memory](../../docs/design.md), [subject divergence](verified-executed-program-divergence.md).

Projecting every declared array element is inexpensive but unsound without an index bound. Recovering the actual signed range before classifying the write costs static-analysis effort and may conservatively reopen domains; it preserves Linux addresses and the design’s complete target obligation. Runtime clamping would change source accesses. P2/P3/P4/P5 require faithful effects and verified targets; the stock verifier remains unchanged and no runtime performance result follows.

For a load, an exact known allocation plus a complete effective-address argument can establish a restricted transformation; the GEP's declared array length alone cannot. Preserving one-past address formation and unrelated larger-allocation accesses costs proof and pattern-exclusion effort. Arbitrary masking can expose convenient stock bounds while redirecting valid Linux accesses to different elements, so it is not an admission fix. The [September 24 exclusions](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96) show the narrower intended scope, rather than validating all opaque-pointer/global shapes.

## Decision and rule location

The September matcher and element-zero projection are retired. Their same-record observation was not a complete allocation rule; today's [design Compilation/Verification and component ownership](../../docs/design.md) requires source-faithful addresses and actual object authority. Complete source-derived dynamic array admission remains **open**, alongside the later member-bound obligations. [Historical implementation](https://github.com/eunomia-bpf/ebpfos/commit/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90), [current safety invariant](../../CONTRIBUTING.md).

The [function-pointer idiom](../history/idioms/function-pointer-calls.md) and [C++ analysis](../../tools/componentizer/static_calls/indirect_calls.h) own source-bound requirements. [Design Components](../../docs/design.md) owns closed verified dispatch.

## Notice it early

Check whether the claimed premise comes from the containing allocation, the GEP source type, or a lost scalar fact. Compare the complete effective offset and access width with the real object, including signed indices and one-past address formation; unchanged sidecar or symbol counts are not an address comparison. The current typed-pointer-store rule adds type checks and does not supply a missing array-capacity argument. [Broad mask and corrected premise](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96), [current memory rule](../history/idioms/memory-model.md).

For a dynamic mask, inspect the exact ordered shift operands and compare a valid bounded count with the real allocation capacity. Use a proposed small allocation whose record advertises a larger count, count values at the source's valid shift limits, and a nonzero element access. Follow the real count/mask value into the final address rather than accepting a hand-authored scale-only fixture. These are unexecuted controls; record field co-location and a matching element size supply neither allocation extent nor a stock pointer capability. [Historical fixture's actual scope](https://github.com/eunomia-bpf/ebpfos/blob/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90/tests/target-upstream-jit-request/test_pointer_provenance.py), [matcher](https://github.com/eunomia-bpf/ebpfos/blob/149b0cfd8d3e1c6ea53ad6a00a2a2278385cce90/tools/component-gen/ebpfos_pointer_provenance_pass.cpp).

Use a returned one-past pointer, a full global allocation with a differently shaped GEP source type, and data and callback fields in the same allocation. Test unbounded, negative/sign-extended and proven in-range indices before treating a store as data-only.

## Related lessons

The [2026-10-10 private-writer check](../archive/experiments/sc-static-calls/PRIVATE-INDEX-PRECONDITIONS-20261010.md)
finds the same prerequisite before a helper call: both callers load a native
function-state pointer from an eight-entry array with recovered index range
`[0, 4294967296)`. The pointer's identity is unresolved before the register
subscript or helper's native parameter can constrain it. All 247 unknown
write summaries remain unknown, and 11 data writes remain data. A separate
non-NULL-select candidate changes no registration/clock effects and is
withheld. This is C++ source evidence, not a source execution, new allocation
proof or admission result; the report's CSV and compressed raw retain it.

[callable storage derived pointers](callable-storage-derived-pointers.md), [nested table modular addresses](nested-table-modular-addresses.md), [indirect callx](indirect-callx.md).

The [initialized flexible-array holder repair](../experiments/v-linking/l9/flexible-initializers/analysis.md)
finds the reverse discovery mistake: an unknown Source array bound hid exact
callback cells in a complete initializer. The global's actual allocated extent
recovers those cells, but extent alone also assigns a later callback field to
an embedded flexible member. The shared Source type walk now preserves whether
the incomplete dimension can occupy the allocation tail; non-tail members and
array elements cannot consume their containing allocation. Final focused tests
and per-view KVM publication pass. The Native guest type remains bounded, so
this establishes neither zero-length Native BTF publication nor general dynamic
array capacity or access authority.

The [Native flexible-tail publication](../../experiments/v-linking/l9/native-flexible-initializers/analysis.md)
continues that repair through the cold publisher. Dropping a VAR to its record
type also dropped the concrete allocation extent. The shared layout helper now
reads the actual VAR/DATASEC span for both the method resolver and kernel map
allocator. Zero-bound tails use that span; fixed dimensions, non-tail embedded
members and array elements retain their own boundaries. A nominal padded prefix
or an unallocated declaration alone supplies no flexible extent. Focused tests
and real incomplete-Native-BTF and bounded-array KVM controls pass without
changing the record type. A renamed flexible allocation still loses its Native
VAR during existing normalization; that separate omission is retained as an
open limit rather than repaired by a guessed span or hand-made declaration.

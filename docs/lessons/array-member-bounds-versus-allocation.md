# LLVM inbounds did not establish an array index bound

An array declaration and LLVM’s inbounds flag do not prove that a runtime index stays inside that member. Treating them as a bound can hide a write into adjacent callable storage and falsely close an indirect target domain.

## What happened

On 2026-09-24 [ab7a50ea](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96) corrected an earlier C++ lowering that treated an `inbounds` array GEP as proof of the element index. The patch explained one-past pointers and accesses into larger allocations, then narrowed index masking to a power-of-two global-array GEP whose uses were direct loads. Its committed IR fixture expected one changed load while retaining a returned one-past pointer, a parameter-rooted allocation and a three-element array. These are source/host controls; the commit gives no new KVM admission or native differential result. The narrowing is not a universal soundness proof: the [whole historical function](https://github.com/eunomia-bpf/ebpfos/blob/ab7a50eaefc2a74612af7d57e004f6c0a3126f96/tools/component-gen/ebpfos_pointer_provenance_pass.cpp) derives the extent from the GEP source type and checks that the base is a global, without comparing that type with the global's actual allocation. Inference: the stated complete-allocation premise still needs independent evidence; a larger global indexed through a smaller GEP array type is an available unexecuted control.

On 2026-10-10 [ee0b236f](https://github.com/eunomia-bpf/ebpfos/commit/ee0b236f) retained a C++ SC control whose variable native-array GEP classified a write as data with an empty callback domain even when it reached the adjacent callback. Requiring source index facts refuses the unbounded classification while retaining bounded cases. Nine exclusions in three core allocator writers reopen; all 587 pointer-value rows are unchanged. Evidence: `results/sc-array-index-effects-20261010.tar.gz`, `baseline-control.json`, `final-control.json`, `checks.json`, and [source controls](../../tools/componentizer/static_calls/test_object_types.cpp). This is host analysis evidence, with no KVM execution or admission gain.

An earlier concrete control appears in the [2026-10-02 kfifo binding record](../history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md). A descriptor advertised 16 bytes while its map member held eight followed by a guard. The stock-loaded one-byte writer reached the guard on its ninth write. A two-byte-element variant similarly crossed `data[16]` when the descriptor required 32 bytes. Both accesses remained inside the map allocation. An explicit accurate byte-capacity relation rejected the short target; layout information alone did not infer that relation. Raw: `results/kfifo-binding-x86-v4-short-20261002/`, `results/kfifo-binding-x86-v6-wide-short-20261002/`. This was hand-specified experimental binding, not automatic source ownership. The same member-versus-allocation distinction later affected callback analysis.

## Root cause

Inbounds constrains the allocated object rather than supplying the subarray’s index range. Narrow indices also sign-extend for GEP addressing; an unsigned-looking bit pattern cannot justify a nonnegative effective offset.

## Options and trade-offs

Projecting every declared array element is inexpensive but unsound without an index bound. Recovering the actual signed range before classifying the write costs static-analysis effort and may conservatively reopen domains; it preserves Linux addresses and the design’s complete target obligation. Runtime clamping would change source accesses. P2/P3/P4/P5 require faithful effects and verified targets; the stock verifier remains unchanged and no runtime performance result follows.

For a load, an exact known allocation plus a complete effective-address argument can establish a restricted transformation; the GEP's declared array length alone cannot. Preserving one-past address formation and unrelated larger-allocation accesses costs proof and pattern-exclusion effort. Arbitrary masking can expose convenient stock bounds while redirecting valid Linux accesses to different elements, so it is not an admission fix. The [September 24 exclusions](https://github.com/eunomia-bpf/ebpfos/commit/ab7a50eaefc2a74612af7d57e004f6c0a3126f96) show the narrower intended scope, rather than validating all opaque-pointer/global shapes.

## Decision and rule location

The [function-pointer idiom](../idioms/function-pointer-calls.md) and [C++ analysis](../../tools/componentizer/static_calls/indirect_calls.h) own source-bound requirements. [Design Components](../design.md) owns closed verified dispatch.

## Notice it early

Use a returned one-past pointer, a full global allocation with a differently shaped GEP source type, and data and callback fields in the same allocation. Test unbounded, negative/sign-extended and proven in-range indices before treating a store as data-only.

## Related lessons

[callable storage derived pointers](callable-storage-derived-pointers.md), [nested table modular addresses](nested-table-modular-addresses.md), [indirect callx](indirect-callx.md).

# Callback buffer and saved-value regression

Original `tnum_sbin` now admits in KVM at **166 processed instructions**;
**2,048 complete calls** match separate native Linux. This closes the next
stop exposed by WK's seven-function emitter repair. One scoped recovery is
measured; containing WK admission, closure and BusyBox credit remain pending.

| Original function | Slots | Processed | Final scoped result |
| --- | ---: | ---: | --- |
| `tnum_sbin` |131|166|Complete object admitted; original and step named checks |
| `_find_next_bit` |282|430|Complete object admitted |
| `find_next_clump8`, real bitmap callee retained |297|433|Complete object admitted |
| `pcpu_next_md_free_region` |118|60|Nullable metadata-pointer arithmetic |
| `pcpu_chunk_refresh_hint`, real allocator callee retained |341|53|Unproved outer restart |
| `bpf_mprog_pos_after` / `bpf_mprog_pos_before` |109 /106|58 /57|Nullable argument access |
| `copy_map_value` |256|6|Unsized argument; body not checked |
| `swiotlb_init_io_tlb_pool` |200|95|Scalar used as destination address |
| `vgacon_adjust_height` / `vgacon_do_font_op` |0 loaded|—|Unresolved externs; open fails before verification |

WK [repaired duplicate retained formals](../../archive/history/wk-runs/wk-20261013T140427Z-callback-metadata.md):
all seven original emitter failures then produce objects. Only `tnum_sbin`
had prior own-body/closure admission. U's first seven-object KVM group shows
that emitter recovery alone leaves its buffer nullable; arithmetic rejects
at79. The other six retain the stops above, without placeholder callees.

[The shared writer-interface routine](../../tools/componentizer/idioms/writer_argument_contracts.h)
now runs before outlining hides source accesses. It preserves the existing
bounded writable-memory ABI in wrapper and step; the type pass uses the same
routine instead of a duplicate implementation. Numeric stores determine the
extent. Pointer storage, source NULL guards, unknown spans, qualifiers and
nonordinary spaces grant nothing. Each call still checks non-NULLness and
writable extent; no LLVM assumption or pointer-field read promotion is added.

`tnum_sbin` already requires65 writable bytes for its unrestricted interface.
Saving its argument hid that requirement from the later type pass. Retaining
it removes the NULL stop, then exposes an unbounded saved index at79. A local
step with a source-initialized counter still rejects at95: the helper widens
scalar callback state. That attempted approach is removed; raw failures stay.

[Private integer storage](../../tools/componentizer/idioms/returning_loop_steps.h)
now retains a source-proved interval across re-entry. For an affine header
PHI with constant start/stride, scalar evolution supplies its unsigned range.
A nonwrapping interval of exactly2^b values is encoded as `v-low` in b bits
and decoded by adding `low`. Every valid source value reconstructs exactly;
every physical input decodes inside that interval. Full-width, non-power and
nonconstant-start cases keep their original representation. Only private saved
integers change; Linux fields, addresses and pointer capabilities do not.
There is no source check, loop cap, early return, kernel rule or budget change.
Here1..64 uses6 bits plus base1, and0..63 uses6 bits plus base0. All64 source
iterations and the terminator remain; the independent step needs no unchecked
index assumption.

The execution fixture admits at173 instructions /14 states. Native Linux
calls the unchanged saved body through its existing four-register value ABI;
value/mask are the original struct fields. Every pair compares all80 bytes,
count/value/mask, return64, padding, prefix and neighboring words. Counts
include0,1,2,7,32,63,64,65,79,80 and full64-bit; the actual80-byte object always
covers the source's65-byte maximum. Invalid pointers and installed kernel
storage are not executed.

The ordinary source pipeline rejects literal NULL. Additional invalid callers
joined to the already described real callee exercise L1 independently: NULL
and one-byte/size128 both reject at5, never execute. The initial source refusal
is retained. The first native/BPF expected-state calculation reverses the
truncation condition and fails at record2 in both guests; `index+1<size` repairs
the observer without changing the product algorithm. Two host-control setup
errors are corrected: eight iterations miss the outlining selection threshold,
and an unrelated variable function also needs renaming in the native object.

Host controls compare768 complete indexed-write calls across16/32/64/128 and63
iterations, plus one source NULL return. Four power-of-two intervals encode;
non-power/nonconstant-start cases refuse narrowing. Existing callback controls
pass, including full wide/nested bounds, branching effects, pointer state and
eight unchanged refusals. The byte suite retains15 extents,29 exclusions and
NULL/type/qualifier checks. A final address-bearing-function exclusion leaves
ten originals and the positive fixture byte-identical, changes only the
still-unresolved console object, and is followed by a final full scoped group.

**What still stops the two priority cores:** no bitmap stop in this real
core/caller group; allocator `md_blocks` stays nullable at60 and its caller
rejects the outer restart at53. [Constructor writers](allocator-writer-layout-20261013.md)
do not yet prove allocation extent, publication or metadata progress.

Raw: `results/u-callback-regression-kvm-20261013/`, compressed;
[2,061 key rows](callback-buffer-regression-20261013.csv),
[runner](callback-buffer-regression-20261013.py). Saved WK140427 seven-function
prefixes and earlier U four-core/caller prefixes are used; no whole-image batch.
Archives retain selected IR, compiler headers/tools, objects, controls and logs.
Canonical IR/BTF/images are read in place. LLVM/Clang18.1.3, BPF v3, KVM four
CPUs/1GiB, unchanged limits. L1 image
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`;
separate native Linux `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The before arm includes WK's metadata repair; this attributes subsequent
NULL/range stops and recovery, not the first causal emitter-loss commit.
**Manual annotations added0 / total1.** Preserved generated65-byte/non-NULL
contracts are checked compiler ABI requirements. Three source parameters are
captured: the tnum buffer and the allocator's two4-byte scalar outputs. Their
steps mirror them, giving six generated formal requirements; this adds no
type/field annotation or field non-null fact.

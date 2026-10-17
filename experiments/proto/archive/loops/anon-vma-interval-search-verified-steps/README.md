# Returning steps for anonymous-memory interval search

**Question.** Can the existing generic loop cut admit
`anon_vma_interval_tree_iter_first`, preserving the extra chain-to-VMA pointer
load and returning the first matching chain rather than its VMA?

**Setup.** Extract the actual leaf from WK's prepared `163930Z` LLVM module.
Reuse the parser's C++ loop cut unchanged. Separate native and eBPF KVM guests
compare 4,896 queries over empty trees and perfect balanced trees of up to
1,023 chains. Each chain points to a separate original-layout VMA; their
placements use independent permutations. Cases cover duplicate starts, exact
boundaries, misses, low/high page offsets, lengths of 1–4,096 pages and mixed
long/short intervals. Native runs the original function and an observation
clone; a separate in-order overlap model checks which chain must be returned.

**Result.** Unsplit rejects at 8,193 jumps after 114,689 processed instructions.
Both returning forms admit, with the primitive and sixteen-call group
independently verified and the 1,000,000-instruction limit unchanged. All
9,792 comparisons preserve the returned chain or NULL, 118,704 ordered reads
and unchanged input objects, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 186 / 946 | 228 / 19 | 11,736 |
| 16 | 249 / 1,231 | 334 / 26 | 0 |

The existing conservative record uses 152 bytes. All pending read prefixes
match native, and the result sentinel stays unchanged through every pending
return. The grouped form completes these finite fixtures in one entry; no
source tree-height or retry bound is added.

**What it teaches.** The same cut handles a walk through one record that
reads its interval from another. It preserves both pointer indirections and
the first matching chain's identity, including duplicate interval keys.
Mixed intervals require maxima computed over the whole subtree. This is a
compiler control-flow result; diagnostic nofault reads leave live typed chain
and VMA pointers, locking, object lifetime and compiled re-entry open.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [attempt](attempts.csv). Compressed raw:
`results/proto-anon-vma-interval-search-verified-steps-20261012-01/`.
The first build and both guests pass; the expected unsplit rejection remains.

Compilation: LLVM 18.1.3/BPF v3. Existing test image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42.
This is explicitly not a pristine upstream image or WK's current L1 image.

The [current native-set plan](../../../../../docs/native-set.md) is followed,
including the freeze on new KOperations. This leaf has no assembly requirement;
no KOperation, native registration, product edit or full batch is built. No
canonical IR/BTF/image is copied. The completed post-set WK failure ranking
was still pending at selection; no WK admission gain is claimed. Python only
orchestrates and reports; LLVM changes and libbpf control are C++.

```sh
python3 experiments/proto/archive/loops/anon-vma-interval-search-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/anon-vma-interval-search-verified-steps/extract.py \
  --raw results/<fresh-run>
```

A retained small `source.bc.gz` can be decompressed and passed through
`--selected <derived-unit-path>` if WK retires its prepared module. Expanded
work is removed after its compressed evidence is retained.

Next distinct candidate: `anon_vma_interval_tree_iter_next`, which combines
this indirection with the parent climb; re-rank it when WK's native-set
results arrive.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.

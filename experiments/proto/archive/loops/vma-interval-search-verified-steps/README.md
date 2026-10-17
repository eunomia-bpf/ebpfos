# Returning steps for the virtual-memory interval search

**Question.** Can the existing generic loop cut admit
`vma_interval_tree_iter_first`, preserving the first overlapping interval and
its augmented-tree pruning, with verifier limits unchanged?

**Setup.** Extract the actual leaf from WK's prepared `163930Z` LLVM module.
Reuse the integer parser's C++ backedge cut, without changing carried-state
encoding. Separate native and eBPF KVM guests run 4,032 queries over private
original-layout VMA objects: empty trees and perfect balanced trees of up to
1,023 nodes, duplicate interval starts, lengths of 1–4,096 pages, low/high
page offsets, misses, exact boundaries and broad overlapping query ranges.
Native runs the original function and an observation clone; an independent
in-order overlap search checks which object must be returned.

**Result.** Unsplit rejects at 8,193 jumps after 98,307 processed instructions.
Both returning forms admit; the step verifies independently, as does the
sixteen-call group. All 8,064 compiled comparisons preserve the original
returned object, all 77,928 ordered reads and unchanged input objects, with
zero errors. The existing conservative record uses 144 bytes.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 176 / 902 | 204 / 17 | 7,632 |
| 16 | 239 / 1,187 | 331 / 26 | 0 |

The processed-instruction limit remains 1,000,000. The sixteen-call form
completes these finite fixtures in one source entry; it imposes no tree-height
bound on the source and establishes no general completion bound.

**What it teaches.** The same backedge cut handles a search whose next node
comes from either child, with different pruning predicates. It preserves
subtree-maximum tests, cached-leftmost rejection, unsigned page-end arithmetic
and the first match among duplicate starts. Diagnostic source reads leave
live typed VMA pointers, mmap locking, object lifetime and compiled re-entry
open. This is a compiler control-flow result, with zero WK admission credit.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native results](native.csv), [attempt](attempts.csv). Compressed raw:
`results/proto-vma-interval-search-verified-steps-20261012-01/`.
The first build and both guests pass; the expected unsplit rejection remains.
The existing test image is SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42.
Compilation uses LLVM 18.1.3/BPF v3. The dirty test image is explicitly not a
claim of a pristine upstream kernel or the current WK L1 image.

The [declared native set](../../../../../docs/native-set.md) changes which
dependencies WK counts as satisfied. Its completed failure ranking was not
available at selection time. This prototype targets the already observed
loop/branch-work class beyond the six hubs; it does not register a native
entry or infer post-set counts. No full batch, product edit or canonical
IR/BTF/image copy runs. Python only orchestrates and reports; LLVM changes
and libbpf control are C++.

```sh
python3 experiments/proto/archive/loops/vma-interval-search-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/vma-interval-search-verified-steps/extract.py \
  --raw results/<fresh-run>
```

If WK retires the prepared module, decompress the small retained
`source.bc.gz` to a temporary derived-unit path and pass `--selected <path>`.
The selected unit is one function, not a canonical module copy. The runner
retains compressed sources, objects and outputs, then removes expanded work.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.

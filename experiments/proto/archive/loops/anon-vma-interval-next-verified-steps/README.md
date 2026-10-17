# Returning steps for the next anonymous-memory interval

**Question.** Can the existing generic loop cut admit
`anon_vma_interval_tree_iter_next`, preserving its parent climb, chain-to-VMA
loads and next matching chain without changing verifier limits?

**Setup.** Extract the actual leaf from WK's prepared `163930Z` LLVM module
and reuse the parser's C++ backedge cut unchanged. Separate native and eBPF
KVM guests compare 8,040 valid iterator requests. Perfect balanced trees have
1–1,023 original-layout chains and separately placed VMA objects. Cases vary
current nodes, duplicate starts, query boundaries, low/high page offsets,
all-black/leaf-red trees and mixed long/short intervals. Native runs the
original and an observation clone; an independent in-order search checks
the next matching chain.

**Result.** Unsplit rejects for an infinite loop at instruction 43, after
619 processed instructions. Step and sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged. All 16,080 comparisons preserve
the next chain or NULL, 169,728 ordered reads and unchanged input objects,
zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 262 / 1,365 | 341 / 29 | 19,488 |
| 16 | 325 / 1,650 | 415 / 33 | 0 |

All three source backedges execute in the single-step form: **384 outer
retries, 8,184 parent climbs and 10,920 subtree descents**. Every pending read
prefix matches native, and the result sentinel remains unchanged. The
conservative record is 272 bytes; no carried-state encoding is refined.
The group finishes these fixtures in one entry, without imposing a source
height or retry bound.

**What it teaches.** The existing cut preserves ancestor selection and the
extra VMA indirection together. The source's parent/color mask stays intact,
and the answer remains the chain object rather than the VMA read for its
interval. Mixed interval ends exercise the outer retry. Address normalization
only changes comparison logs, preserving both low tag bits and the actual
word returned to source code. Live typed objects, locking, lifetime and
compiled re-entry remain open; diagnostic nofault reads isolate control flow.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [attempt](attempts.csv). Compressed raw:
`results/proto-anon-vma-interval-next-verified-steps-20261012-01/`.
The first build and both guests pass; the expected unsplit refusal remains.

Compilation: LLVM 18.1.3/BPF v3. Existing test image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42.
This is explicitly not pristine upstream Linux or WK's current L1 image.

The [current native-set plan](../../../../../docs/native-set.md) is followed. WK
has declared 50 functions, while native registration/admission results remain
pending. This prototype needs no assembly lowering and builds no KOperation,
native registration or product change. It runs no full batch and copies no
canonical IR/BTF/image. No WK admission gain is claimed. LLVM changes and
libbpf control are C++; Python only orchestrates and reports.

```sh
python3 experiments/proto/archive/loops/anon-vma-interval-next-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/anon-vma-interval-next-verified-steps/extract.py \
  --raw results/<fresh-run>
```

If WK retires the prepared module, decompress the retained small derived
`source.bc.gz` and pass `--selected <derived-unit-path>`. Expanded work is
removed after compressed sources, objects and guest outputs are retained.

The four VMA/anon-VMA search and iteration questions are now measured.
Next distinct candidate: `trace_array_find`'s list walk with a string
comparison, subject to re-ranking against WK's native-set results.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.

# Returning steps for the next virtual-memory interval

**Question.** Does the existing generic loop cut admit
`vma_interval_tree_iter_next`, preserving its tagged-parent climb, subtree
search and outer retry, without changing verifier limits?

**Setup.** Extract the actual leaf from WK's prepared `163930Z` module. Reuse
the parser's C++ backedge cut unchanged. Separate native and eBPF KVM guests
compare 8,040 valid iterator requests over perfect balanced trees of 1–1,023
original-layout VMA objects. Fixtures vary the current node, duplicate starts,
query boundaries, low/high page offsets, all-black/leaf-red trees and uniform
or mixed interval lengths. Native runs the original and an observation clone;
an independent in-order search checks the next matching object.

**Result.** Unsplit rejects at 8,193 jumps after 98,310 processed instructions.
Step and sixteen-call group verify independently with the 1,000,000-instruction
limit unchanged. All 16,080 comparisons preserve the next object or NULL,
156,624 ordered reads and unchanged input objects, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 257 / 1,365 | 362 / 27 | 19,488 |
| 16 | 320 / 1,650 | 419 / 34 | 0 |

The one-call form exercises all three cuts: **384 outer retries, 8,184 parent
climbs and 10,920 subtree descents**. Its result sentinel remains unchanged
through every pending return. The conservative record uses 280 bytes; no
carried-state encoding is refined. The grouped form completes these fixtures
in one entry, without imposing a source tree-height or retry cap.

**What it teaches.** Cutting nested backedges preserves the iterator's current
ancestor and search position across pending returns. The source's `& ~3`
parent-address mask remains intact, and each tested current interval is a
valid match for the query. Mixed interval ends matter: uniform lengths leave
the outer skip/retry path untested. Tagged addresses are normalized only in
comparison logs; actual pointer bits are returned unchanged to source code.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [attempts](attempts.csv). Compressed raw:
`results/proto-vma-interval-next-verified-steps-20261012-01/` and `-02/`.
Both builds and both pairs of guests pass. The first run is the narrower
uniform-length control; the final result is `-02/`.

Compilation: LLVM 18.1.3/BPF v3. Actual test image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42.
This is the existing test image, not pristine upstream Linux or WK's current
L1 image. Diagnostic nofault reads leave live typed VMA pointers, mmap locking,
object lifetime and compiled re-entry open. No WK admission gain is claimed.

The [current native-set plan](../../../../../docs/native-set.md) is followed.
Its completed WK failure ranking remains pending at selection time; this
prototype targets the previously recorded loop/branch-work class beyond the
six hubs. It changes no native-set registration, product code or verifier.
No whole-image batch or canonical IR/BTF/image copy runs. Python orchestrates
and reports; transformations and libbpf control are C++.

```sh
python3 experiments/proto/archive/loops/vma-interval-next-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/vma-interval-next-verified-steps/extract.py \
  --raw results/<fresh-run>
```

If the prepared module is retired, decompress the retained small derived
`source.bc.gz` and use `--selected <derived-unit-path>`. Expanded work is
removed after compressed source, object and guest evidence is retained.

Next distinct candidate: the anon-VMA interval tree's different field layout,
subject to re-ranking against completed WK native-set results.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.

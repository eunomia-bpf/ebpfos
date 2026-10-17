# Allocator search: rejecting an unpopulated window and restarting

**Question.** Can the existing generic loop cut preserve
`pcpu_find_block_fit`'s populated-page rejection, search restart and signed
result after inlining its real fit and bitmap helpers?

**Setup.** One Linux root and three real callees from WK's prepared
`163930Z` module. Inline four calls, promote two private integer locals,
then apply the unchanged cut to five source backedges. Reuse the landed
TZCNT and trailing-zero-count compiler passes; no new KOperation. Separate
native/eBPF KVM guests test 2,688 private metadata/population configurations.
Native runs the original closure, with its original assembly, plus a read
observer. An independent free-bit/page model checks the search start or `-1`.

**Result.** Unsplit code rejects an infinite loop at instruction 266 after
520 processed instructions. Both returning forms verify independently, with
the one-million limit unchanged:

| Calls per entry | Processed instructions / states | BPF slots / JIT bytes | Pending returns |
|---:|---:|---:|---:|
| 1 | 1,584 / 92 | 1,064 / 5,533 | 26,169 |
| 16 | 1,647 / 100 | 1,127 / 5,818 | 1,453 |

All **5,376 comparisons** preserve results, unchanged source memory and
**352,038 ordered reads**, zero errors. This includes 3,140 negative-result
comparisons across the full saved result. Pending prefixes and the distinct
result sentinel match; completed/invalid-state controls leave memory unchanged.
The conservative record is 1,216 bytes/146 spills, in checked map memory;
no encoding refinement. The common diagnostic map is 218,144 bytes.

Single-step execution covers every cut:

| Source backedge | Executed returns |
|---|---:|
| Initial fit scan | 980 |
| Caller population retry | 15,780 |
| Search for a zero population bit | 8 |
| Search for a set population bit | 8 |
| Resumed fit scan | 9,393 |

**What it teaches.** The cut handles a caller retry containing real inner
loops and compiler-promoted output locals. Every caller retry count equals
the model's next-window count, case by case. A rejected window must restart
at the source's next page with candidate size reset; resumption retains that
assignment and its new offset. Population searches are bounded by the current
window, rather than searching arbitrary later pages. Skipping the population
check reads no bitmap words. Word-boundary cases exercise both bitmap loops.

[Analysis](analysis.md), [measurements](measurements.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [comparisons](cases.csv), [native controls](native.csv),
[attempts](attempts.csv). Compressed raw:
`results/proto-percpu-populated-fit-verified-steps-20261012-01/` and `-02/`.
The first run executes both guests with compact statistics. The second loads
only the exact two admitted objects with full logs, executing no source entry;
step/group named successes, work/states and loaded sizes match. A host LoopInfo
read of the retained unrestricted unit records the five loop depths.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Four vCPUs/1 GiB per guest. This is not pristine
upstream Linux or WK's current L1 image. Private read adapters leave live typed
allocator objects, locking, caller ownership, same-CPU runtime re-entry and
general equivalence open. No runtime timing or WK admission gain is claimed.

The [native-set plan](../../../../../docs/native-set.md) is followed; its completed
WK ranking remains pending at selection. No registration, product edit or
whole-image batch. Canonical IR/BTF/image stay in place; the retained unit
contains only this small closure. LLVM transformation/libbpf control are C++;
Python orchestrates and reports.

```sh
python3 experiments/proto/archive/loops/percpu-populated-fit-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/percpu-populated-fit-verified-steps/retry.py \
  --raw results/<fresh-run> --out results/<fresh-named-loads>
python3 experiments/proto/archive/loops/percpu-populated-fit-verified-steps/extract.py \
  --raw results/<fresh-run> --retry results/<fresh-named-loads>
```

If WK retires the prepared module, decompress retained `source.bc.gz` and
pass `--selected <derived-unit-path>`. The runner uses the recorded WK compiler
plugins; expanded work is removed after compressed evidence is retained.

Next distinct candidate: `pcpu_find_zero_area`'s largest skipped interval and
alignment tie, subject to WK's completed native-set ranking.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.

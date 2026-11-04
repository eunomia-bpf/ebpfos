# Two descending searches for the descriptor table size

## Question

Can the unchanged loop cut admit `sane_fdtable_size`, including its optional
second bitmap search, while preserving the result and the exact read order?
The preceding dumpable-flags prototype listed this target. Completed WK
`163930Z` records **842 overlapping BusyBox paths blocked**; its load exceeds
the instruction budget before an own-body verdict, rather than reporting a
rejection of this named body. [priority.csv](priority.csv) keeps that distinction.
The matching-image native-set ranking remains pending.

Existing bitmap prototypes measure a forward search or a search for free
space. This function searches backward, optionally searches again below a
range being closed, then rounds up to 64 descriptors. It has no sysctl limit
check: the previous candidate description's “configured limits” was imprecise.

## Setup

Read one recursive extraction from canonical LLVM 18.1.3 IR in place. The
physical source interface has an unsigned maximum count, the bitmap pointer
and an optional `fd_range` pointer. Its real `_find_last_bit` body is inlined
at both call sites. Reuse the frozen, landed BSR lowering; build no new
KOperation. The saved zero-count pass is also run and reports no intrinsic
left to lower. C++ applies the existing
[generic cut](../integer-parser-verified-steps/shape.cpp), without changing its
saved-state representation. Compare an uncut control with one or sixteen
step calls per entry.

A separate native KVM guest runs both the original body, retaining its BSR
assembly, and an observation clone. An independent bit-by-bit model checks
answers. A second KVM guest runs the compiled forms with checked private read
adapters and compares every trace prefix and complete input image against the
native observation. Those adapters establish no live Linux pointer authority.
Native code handles no compiled call.

Cases vary empty maps, low/high/mixed bits, every bit through position 128,
partial final words and stored bits beyond the logical end, sizes through
65,536, and seven optional-range conditions. Reads of both range endpoints
remain in source order and are conditional. All-empty or fully removed tables
return 64. This covers private scalar/data inputs, not actual descriptor
ownership, locking or compiled `dup_fd` execution. Nonmultiple counts are
bitmap boundary diagnostics; real descriptor tables use multiples of 64.

## Result

| Form | Admission / verifier work | Completed comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | rejects at 1,000,001 processed instructions | unrun | unrun |
| One call per entry | admitted; 1,811 processed instructions | 1,442 | 71,823 |
| Sixteen calls per entry | admitted; 1,874 processed instructions | 1,442 | 4,262 |

The limit remains 1,000,000 instructions. Both returning forms have complete
named global-function checks; the sixteen-call group is checked separately.
They contain 364/427 BPF instruction slots and 1,783/2,068 JIT bytes.
All **2,884 compiled comparisons and 150,778 ordered reads** match the separate
native guest, with zero result, input, access, resumption or trace errors.
The original, observation clone and model agree on all 1,442 native cases.
The first/second search takes 62,832/8,991 measured backedges respectively;
157 cases execute the second search's backedge. Maximum pending returns fall
from 1,023 to 63 per request with sixteen calls; this changes entry grouping,
not the work completed or the verifier limit. Completed and invalid-phase
re-entry controls preserve the whole record and source image.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`; four-vCPU, 1-GiB KVM. This dirty image differs
from pristine upstream and WK's current L1 image; its verifier/JIT and budgets
are unchanged. No whole-image or BusyBox closure gain follows from this fixture.

The first native run aborts during fixture initialization: storing deliberately
out-of-range tail bits needs room beyond the 65,536-bit logical bitmap. Its
incomplete output is retained. The second enlarges only the private fixture
and adds both source-edge checks. The third loads the exact positive objects
for complete named evidence, without executing source entries.

## Exact compiler shape for U

There are two distinct natural loops, one per inlined `_find_last_bit` call.
Each reads a masked word, returns its highest set bit on success, or decreases
the word index. Only a taken edge to that same search header is cut; the
zero-index exhaustion edge and the normal exits retain their source behavior.
Phase 1 resumes the first search (`_find_last_bit.bb.2.i2`), phase 2 the second
(`_find_last_bit.bb.2.i`). Stores for the new index/mask and cross-block values
precede the pending return. The range check and initialization of the second
search occur on the original path, rather than on every resumption.

The unchanged full-width record has 34 cells/272 bytes: cells 0–3 hold the
wrapper arguments (maximum count and optional range address, two unused),
cell 4 selects the phase, cell 5 holds the result, and 28 cells hold demoted
cross-block integers and pointers. These retain the search index, first-word
mask, search count, range address, source predicates and exit/join values.
The [shared description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
gives the exact demotion and edge-store rule. Phase 0 enters the original
capture block; 1/2 resume their own headers; phase 3 returns already complete.
A taken backedge returns 0; completion returns 1; NULL/invalid phase returns 2.
Sixteen finite ordinary calls can share an entry without capping source work.
The completed result is never written during a pending return.

## What it teaches

Results, read prefixes and both source edges must be checked together: a
range that contains the last open descriptor can require a fresh descending
search over words already visited. A continuation must neither replay the
first search nor skip initialization of the second. The tests retain repeated
reads rather than substituting cached words. Live concurrent writers and
pointer lifetimes remain separate compiler/runtime obligations.

No native registration, product change, new KOperation, whole-image admission
gain or timing result is claimed. Next distinct BusyBox candidate:
`ktime_expiry_to_cycles`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native observations](native.csv),
[boundaries](boundaries.csv), [coverage](coverage.csv), [attempts](attempts.csv).
Raw: `results/proto-fdtable-size-20261012-01/` through `-03/`; raw is compressed.
Execution evidence is in `-02/`; named loads are in `-03/`.

```sh
python3 experiments/proto/archive/loops/fdtable-size-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/fdtable-size-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/fdtable-size-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run> --failed results/proto-fdtable-size-20261012-01
```

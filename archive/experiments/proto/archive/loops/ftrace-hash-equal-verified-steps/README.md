# Hash comparison across three nested loop cuts

**Question.** Can the unchanged generic loop cut admit Linux `ops_equal`,
preserving the left bucket and entry while a right-table lookup returns pending?
Completed WK `084455Z` records a verifier jump-limit rejection on **838 overlapping
BusyBox paths**. Top and next-layer loop questions already have measurements;
no earlier prototype measures this comparison. [Selection](priority.csv).

**Setup.** Extract one original canonical LLVM 18.1.3 leaf, including its real
inlined lookup. Reuse the parser's [C++ backedge cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU native/eBPF KVM guests run 403 private hash pairs
with 1/4/256 left buckets, 1/8/256 right buckets and 0–63 entries. Plans cover
reordered equal sets, missing keys, unequal counts, NULL/empty/modified tables,
aliases, full-width keys and long collision chains. Duplicate entries and
inconsistent counts are explicitly diagnostic inputs. Native original and
observation clone match an independent membership/count model.

**Result.** Uncut rejects at 8,193 jumps after 95,637 processed instructions.
Primitive and group verify independently with the 1,000,000-instruction limit
unchanged. All **806 compiled comparisons** preserve the Boolean result,
**208,922 ordered reads** and complete input bytes, zero errors. Every pending
read prefix matches native and keeps the answer unpublished.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 257 / 1,360 | 416 / 31 | 51,403 |
| 16 | 320 / 1,645 | 479 / 39 | 3,089 |

The unchanged full-width representation uses a 256-byte record with 26 spills.
It is the existing conservative treatment of cross-block values and PHIs;
this experiment changes no carried-state encoding.

**What it teaches.** This source nests one lookup inside the traversal of
another table. A returning lookup cannot restart the outer scan or reload its
left key. Its source reads the right exponent and bucket array once per
nonempty left bucket, retaining them through every entry in that bucket.
The cut preserves that capture as well as the current search position.

## Exact compiler shape for U

The original leaf has no external callee or machine instruction to import.
The three source loops remain structurally intact until the generic cut.
Block labels below are from the retained `PRE_CUT` LLVM listing. Cut only the
taken backedge after its source effects and predecessor PHI stores:

| Phase | Source edge | State retained at the return | Resumption |
|---:|---|---|---|
| 1 | `ops_equal.bb.18` → `ops_equal.bb.12` | Incremented left bucket index; captured left bucket pointer and `1 << size_bits`; captured right hash pointer | Read the next left bucket head. The initial empty/count checks and left exponent read do not repeat. |
| 2 | `ops_equal.bb.17` → `ops_equal.bb.14` | Already-read next left entry; current bucket index; right bucket array, zero-exponent test and hash shift sampled for this left bucket | Read the next left entry's key and compute its right lookup bucket. |
| 3 | `ops_equal.bb.16` → `ops_equal.bb.15` | Current mismatching right entry; the left key and left entry; both outer positions and captured hash parameters | Read that right entry's `next` field, then compare the following entry's key. The next pointer has not been read before this cut. |

The input capture maps both original pointers to the record. The shared cut
spills every cross-block SSA value and PHI, including the values above and
conservative intermediate addresses; predecessor stores happen before pending
returns. Record word 4 selects the saved header; word 5 remains a result
sentinel until the complete source return. Phase 0 performs the original entry;
phases 1/2/3 select these headers; phase 4 returns completed status; invalid
phases refuse unchanged. A sixteen-call group stops early on completion and
otherwise returns pending after sixteen finite primitive calls. It sets no
source bucket, chain or retry limit.

The one-call form executes **13,119 bucket continuations, 3,039 left-entry
continuations and 35,245 right-entry continuations**. An independent native-read
parser recovers each count and checks it against the corresponding pending
phase. [Cut extract](boundaries.csv). Completed re-entry is idempotent.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native histories](native-edges.csv). Compressed raw:
`results/proto-ftrace-hash-equal-20261013-01/`. The existing #63 dirty diagnostic
image has SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT and budgets are unchanged, and its context differs from WK's
L1 image. These are checked private source-access adapters, leaving live object
lifetime, locking, typed authority and compiled re-entry open. No original WK
admission gain, product change, native-set entry, new KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/ftrace-hash-equal-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/ftrace-hash-equal-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads canonical IR, libbpf and image in place. `--source` can consume
the retained compressed selected leaf; `--wk-report` selects the completed
ranking report. C++ transforms LLVM and controls libbpf; Python orchestrates
and checks reports.

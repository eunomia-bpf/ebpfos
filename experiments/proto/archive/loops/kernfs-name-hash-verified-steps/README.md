# Save a namespace ID across both passes over a kernfs name

## Question

Can the existing loop cut admit `kernfs_name_hash` while preserving the
namespace ID read before `strlen`, the second pass over the name, full-width
rolling arithmetic and the final reserved hash values? Completed WK
`084455Z` records this unmeasured function on **838 overlapping BusyBox
paths**, state `not_checked`, cause `verifier_limit: BPF program is too large`.
The private baseline below reproduces that processing-limit failure. These
shared paths are not predicted isolated admission gains.

WK's STATUS and previous BusyBox next-layer functions already have prototype
measurements for their leading loop blockers. Existing READMEs were checked
before selection. A source inspection of `strstr` showed mostly the comparison
loops already measured for [strnstr](../strnstr-verified-steps/README.md); no
compilation or guest repeats that question. [selection.csv](selection.csv)
retains the inspection and the distinct hash selection; [priority.csv](priority.csv)
retains WK's ranking.

## Setup

Extract only canonical `kernfs_name_hash` and its real `strlen` definition
from `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, LLVM 18.1.3.
The source is `kernel/fs/kernfs/dir.c` and `kernel/include/linux/stringhash.h`.
C++ [shape.cpp](shape.cpp) inlines that actual length helper for BPF and the
native observation clone, then calls the [existing generic cut](../integer-parser-verified-steps/shape.cpp)
unchanged. The original native body keeps its real helper call; rename that
helper to avoid replacing the controller's libc symbol. No source algorithm
is substituted.

The configured namespace layout is 256 bytes, with its u64 `ns_id` at offset
96. A non-NULL private namespace supplies that field; NULL supplies zero and
performs no namespace read. Native backing is aligned to 64 bytes, retaining
the source field load's 32-byte alignment. Other namespace fields contain
decoys and must not be read. Private compiled readers preserve byte and
little-endian eight-byte accesses, their values and order.

Separate four-vCPU, 1-GiB KVM guests run the original native code and the
stock-verifier/JIT forms. There are 950 fixtures: name sizes
0/1/2/7/8/15/16/31/32/127/255/1,023/4,095; repeated ASCII, varied bytes,
high bytes and embedded NUL with a nonzero tail; NULL/zero/full-width namespace
IDs; and unaligned names. Another 510 cases cover every nonzero byte with
NULL and a high namespace ID. Eighteen salts chosen by modular inverse force
the unreserved final value to 0, 1 or INT_MAX, using empty/three-byte/31-byte
names. Six names alias the character representation of the namespace ID.

The arithmetic model computes the name's affine coefficients modulo 2^64,
then combines them with the namespace salt and applies the final mask/reserved
values. It does not call the original function or reproduce its length/read
schedule. Both native original and observed clone are checked against it.
Each compiled pending entry must preserve the native read prefix, complete
input bytes and untouched result sentinel. Done/invalid entries must make no
changes.

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes | Comparisons | Pending returns |
|---|---|---:|---:|---:|---:|---:|
| Actual uncut body through the private reader | -E2BIG at 1,000,001 processed | 1,000,001 | — | — | 0 | 0 |
| One verified step | accepted | 342 | 224 | 1,163 | 950 | 314,783 |
| Sixteen ordinary calls to the same step | accepted | 405 | 287 | 1,448 | 950 | 19,362 |

The verifier limit remains **1,000,000** and its analyses are unchanged.
The step and sixteen-call group receive named independent success.
All **1,900 separate-native/JIT comparisons pass**, preserving exact u32
answers, input bytes and **634,558 ordered reads**, zero errors. All 950
original native calls also match the arithmetic model and observed clone.
First builds and both guests pass, with no admission retry or source cap.

Each form reproduces exactly 643 namespace-field reads, 158,793 length-scan
reads and 157,843 hash-byte reads. The namespace read, where present, occurs
first. The length pass includes one terminating NUL; the hash pass rereads
exactly the preceding nonzero bytes and does not hash the NUL or tail.
Native trace-derived taken-edge counts match all single-step pending returns:
157,843 length edges and 156,940 hash edges. Sixteen-call pending phases are
9,614/9,748. Both phases return/resume in both forms. Maximum pending counts
are 8,189/511; no fixture guard stops a case.

The eighteen reserved-value cases produce six answers each of 2, 3 and
INT_MAX-1. All six aliases agree, including an empty name, names of lengths
2/3/4 and two eight-byte names. [special-cases.csv](special-cases.csv) retains
those inputs/results. The largest observed native trace has 8,192 reads,
below the 16,384-event diagnostic buffer.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and
binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
LLVM 18.1.3/BPF `v3`. This existing diagnostic image differs from pristine
upstream and WK's L1 image; its verifier budgets are unchanged.

## Exact transformation for U

The source first selects the namespace ID (or zero), then completes the
actual `strlen`. Preserve the returned i64 length's **original truncation to
unsigned i32**. A zero truncated length skips byte hashing but still mixes
and reserves the salted result. Do not move the namespace load after the
length scan or perform it again on resumption.

| Phase | Exact cut | Saved state and direct resumption |
|---|---|---|
| 1 | `strlen.bb.1.i -> strlen.bb.1.i`, after a nonzero byte | Save the next length cursor, original name, selected namespace ID and exit joins. Resume at the next byte read. The terminating NUL takes the original forward exit, computing the pointer difference once and truncating it to i32 before the hash loop. |
| 2 | `kernfs_name_hash.bb.3 -> kernfs_name_hash.bb.3`, after a hash iteration whose decremented count is nonzero | Save remaining i32 count, next name pointer and the newly computed u64 hash. Resume the next iteration directly. The count decrement, pointer advance, byte load and multiply-by-11 have already happened; do not repeat them or restart either pass. |

For each hash iteration the actual canonical IR zero-extends the loaded byte
and computes
`next_hash = (hash + (byte << 4) + (byte >> 4)) * 11`
with wrapping u64 additions/multiply. The byte shift's `nuw`/`nsw` flags remain
valid for all 0–255 bytes and are retained. The remaining count stays i32;
the original u64 namespace ID and rolling hash stay u64.

The final iteration follows the original forward exit without a pending
return. Multiply the selected final hash by 7046029254386353131 modulo 2^64,
shift right 32, and mask to 31 bits. Values 0/1 become 2/3; INT_MAX becomes
INT_MAX-1. Preserve the actual source select/minimum instructions. Store the
zero-extended u32 answer, set phase 3 and return done. No final hash mixes or
reserved-value tests are replayed on a done entry.

The unchanged record has **22 full-width cells / 176 bytes**: eight
cross-block values, six PHIs and two generated PHI reload spills.

| Cells | Saved values |
|---|---|
| 0/3 | Unused |
| 1/2 | Original name and nullable namespace pointers |
| 4/5 | Phase and full answer word |
| 6/7 | Captured name and namespace pointers |
| 8 | Namespace ID loaded on the non-NULL path |
| 9 | Advanced length cursor |
| 10 | Length truncated to original unsigned i32 |
| 11–13 | Decremented count, advanced hash cursor, newly computed u64 hash |
| 14 | Namespace ID PHI, including NULL's zero |
| 15 | Length-loop cursor PHI |
| 16–18 | Hash-loop remaining count, rolling hash and cursor PHIs |
| 19 | Final-hash exit PHI |
| 20/21 | Existing generic reload spills for cells 14/15 |

PHI incoming stores occur before the redirected taken edges return pending.
The i32 count is zero-extended into its existing 64-bit cell and truncated on
reload, with no encoding refinement. [saved-values.csv](saved-values.csv)
gives every cell's actual definition and incoming PHI values;
[source-values.csv](source-values.csv) records pre-cut IR definitions.
The sixteen-call wrapper is a straight-line sequence of ordinary calls,
returning early on done/invalid status. External re-entry continues until
source completion, with no name-length or hash-iteration cap.

## What it teaches

A string pass can require both a saved pre-scan scalar and a saved full-width
accumulator. Here the namespace ID must survive the whole length pass; the
hash pass must start at the original name and retain the source's narrowing
of its length. A final 31-bit answer does not justify narrowing the rolling
hash: its high bits participate in the final multiplication and shift.
Aliases and reserved-output fixtures exercise these distinct stages without
changing the compiler representation.

These are immutable private name/namespace fixtures and read adapters, not
admission of live kernfs callers. Namespace lifetime, live pointer bounds and
typed saved pointers, and compiled runtime re-entry remain open. No product
rule, whole-image batch, native-set registration or new KOperation is added.
WK must measure any compiler integration gain.

[Short analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [native read/edge checks](native-edges.csv),
[comparisons](cases.csv) and [attempts](attempts.csv) accompany compressed raw
`results/proto-kernfs-name-hash-20261013-01/`. Both source-only inspections are
cited in the analysis. Python is limited to orchestration and reports.

# Preserve scheduler tree removal across six loop cuts

## Question

Can the unchanged back-edge cut admit Linux `__dequeue_entity` while preserving
its tree mutations and scheduler sums, including writes before a pending return?
The bitmap-area prototype listed this next. Completed native-aware WK
`wk-20261012T212637Z` records a loop-bound blocker on **844 overlapping BusyBox
paths**; [priority.csv](priority.csv) retains the selection. Existing prototype
READMEs contain no measured augmented scheduler-tree removal. Earlier tree
walks do not answer preservation of rotations, recoloring and partial writes.
The next WK run remains incomplete; this is priority evidence, not a new
whole-image admission count.

## Setup

C++ closes the selected original IR over `__rb_erase_color` and
`min_vruntime_cb_rotate`. Ordinary recursive extraction leaves the rotation
callback as a declaration, so the selected extraction explicitly includes it.
Seven actual calls inline, including the resolved rotation callbacks. There
are no assembly sites or source local allocations. The existing generic cut
is reused without changing its carried-state encoding. No product pass,
registration, KOperation or source bound is added.

Two separate four-vCPU, 1-GiB KVM guests run the original native object and the
compiled forms. The native guest also runs an observation clone from the same
initial bytes; its complete final tree must match the unobserved original
before its access sequence supplies the oracle. Observers translate private
fixture addresses, including the packed parent/color word, and record every
original 4/8-byte read and write. Compiled source accesses use the same bounded
private bytes. This transport grants no access to live Linux objects.

The 867 requests remove every node from complete all-black trees of 1, 3, 7,
31 and 63 nodes and from independently constructed red-black trees of 5, 10
and 31 nodes. Insertion orders are ascending, descending, alternating extremes
and balanced order. Three data patterns cover virtual-time ordering across the
signed boundary and unsigned wrap, weight shifts 0/10/63, and the source's
minimum shifted weight of two. Slice values are equal within each tree;
differing slice aggregates are outside this experiment's result.

An independent model checks inorder membership, parents, colors, black height,
cached first node, minimum virtual time, slice aggregates and remaining weighted
sums. Unassigned bytes must remain unchanged. Erased nodes retain the stale
links left by the original source; final byte comparisons include them.
After **every** compiled return, the full input image must equal the initial
image plus exactly the native writes observed so far. A partial tree is not
required to satisfy the completed-tree invariant.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 39; 71 processed | unrun | unrun |
| One step per entry | admitted; 3,826 processed | 867 | 1,985 |
| Sixteen steps per entry | admitted; 3,889 processed | 867 | 0 |

All **1,734 comparisons**, **135,840 ordered accesses** and **35,704 writes**
match separate native execution, zero errors. The 867 unobserved originals and
867 observation calls match the final-tree model. All 1,985 pending prefixes
preserve the exact partial writes and the completion sentinel. Done and invalid
phase re-entry preserve the entire record and input. Maximum pending returns
are ten; all measured calls therefore finish within a sixteen-step entry.
Sixteen is a grouping width, not a source completion bound.

Both returning forms have a complete named independent global check; the
1,000,000-instruction verifier limit is unchanged. They use 2,622/2,685 BPF
instruction slots and 13,948/14,233 JIT bytes. The unchanged record is **294
64-bit cells, 2,352 bytes**, including **288 spilled values**. LLVM reports zero
local stack bytes for the returning bodies; the record lives in the fixture
map. The 119,840-byte map includes input and traces and is not a runtime
state-size measurement.

The one-step form returns at successor descent 96 times, propagation toward
the successor 57 times, propagation toward the root 359 times and black-height
repair 1,473 times. The two cached-successor back edges have no pending returns
in this valid-tree cohort. They remain cuts in the admitted source unit.
These phase counts come from compiled execution; native back edges were not
separately instrumented. Ordered source accesses and exact write prefixes are
the independent differential check.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This existing dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT semantics and budgets are unchanged.

## Exact compiler shape for U

Cut only the taken source back edges below, after predecessor stores for PHIs
and after all source effects in that iteration. Each loop has depth one.
Labels are original blocks numbered within their source function before actual
helper inlining; `i` marks a block from the inlined repair helper.

| Phase | Taken edge: latch → header | Resume operation |
|---|---|---|
| 1 | `__dequeue_entity.bb.3` → same block | Read the next left child while computing the cached successor. |
| 2 | `__dequeue_entity.bb.5` → `__dequeue_entity.bb.4` | Continue the cached-successor parent climb with the updated node. |
| 3 | `__dequeue_entity.bb.19` → same block | Continue the left descent with the new successor and its parent. |
| 4 | `__dequeue_entity.bb.40` → `__dequeue_entity.bb.21` | Recompute the next ancestor's aggregates before reaching the successor. |
| 5 | `__dequeue_entity.bb.67` → `__dequeue_entity.bb.48` | Recompute the next ancestor's aggregates toward the root. |
| 6 | `__rb_erase_color.bb.13.i` → `__rb_erase_color.bb.1.i` | Continue black-height repair with the updated parent and deficient child. |

The unchanged spill rule saves every SSA value used outside its defining
block, PHI edge values, and cross-block uses introduced by PHI demotion. It
uses full 64-bit cells; pointer bits remain fixture address values. This saves
node/root/successor/parent/sibling cursors, colors, side choices, aggregate
intermediates and scheduler arithmetic where they cross blocks. No smaller
encoding or per-loop packing is attempted.

Cells 0/1 supply the runqueue and entity addresses, cells 2/3 are unused,
cell 4 is the phase and cell 5 is the diagnostic completion word for this void
source function. Cells 6–293 hold the 288 spills. Phase zero captures the two
arguments and starts the original entry. A pending return stores phase 1–6 and
returns status zero. Resumption dispatches directly to the corresponding
header and reloads saved values: it does not repeat cached-first handling,
successor splicing, aggregate writes, earlier rotations or weight subtraction.
Source completion stores completion word zero and phase seven, then returns
status one. Phase seven returns one without effects; invalid phase returns
two without effects. The sixteen-call wrapper stops as soon as status is
nonzero and returns pending if all sixteen calls are pending.

## What it teaches

The existing generic split preserves a mutating tree, including unfinished
repair, under the private fixture contract. Closing the actual callback is
necessary; a callback declaration is not a closed source body. The same spill
rule also produces substantially more saved state here than in read-only
walks. Admission does not settle record placement or switching cost.

A pending tree can contain an unfinished source mutation. The enclosing
scheduler call must retain its runqueue protection and object lifetime through
resumption, and replacement must preserve that whole-call state. This
experiment does not establish those live context, locking, typed field/write
or caller contracts. It establishes no product admission gain, BusyBox boot,
universal termination proof or performance result.

Raw: `results/proto-fair-dequeue-20261013/` and
`results/proto-fair-dequeue-20261013-preflight/`, compressed and untracked.
The first preflight link fails `wchar_size`; the corrected build uses the source
ABI's `-fshort-wchar`. Both logs remain. [Analysis](analysis.md) and the adjacent
CSVs retain the measurements and attempt scopes. Reproduce with:

```sh
python3 experiments/proto/archive/loops/fair-dequeue-verified-steps/run.py --out results/<new-run>
python3 experiments/proto/archive/loops/fair-dequeue-verified-steps/extract.py --raw results/<new-run>
```

The default source is the retained selected preflight extraction. To regenerate
it, read canonical `linked-ir.bc` in place with `llvm-extract-18 --recursive
--func=__dequeue_entity --func=min_vruntime_cb_rotate` and compress the selected
output; pass it with `--source`. Never copy the canonical module.
Next distinct BusyBox candidate: `chacha_permute`, a program-size blocker on
845 paths in the last completed WK, subject to re-ranking. It asks about code
size and outlining rather than refining carried loop state.

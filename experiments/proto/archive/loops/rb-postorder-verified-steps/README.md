# Preserve the next node in postorder

## Question

Can the unchanged loop cut admit `rb_next_postorder` while preserving parent
selection, left-first descent and the complete postorder sequence?
The constant-table prototype listed this next target. Completed WK `163930Z`
records a loop-bound blocker on **five overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking remain pending. No prior postorder prototype was measured.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The source
already inlines `rb_left_deepest_node`; it has one loop and no real callee or
assembly. C++ observes the original field reads and applies the
[unchanged generic cut](../integer-parser-verified-steps/shape.cpp).
No source bound, encoding refinement or new KOperation is introduced.

Separate four-vCPU, 1-GiB KVM guests test 3,413 requests on fifty fixed trees.
Native runs the original and an observation clone. An independent recursive
left/right/parent enumeration selects the expected next node. Each node and
NULL request runs separately; the report composes measured returned addresses
into the whole postorder sequence for native and both compiled forms.

Six complete all-black trees through 255 nodes satisfy red-black balance.
Other diagnostic trees include left/right/alternating chains, a right sibling
with a long chain, and forks whose populated right branch must be skipped when
left exists. They need not satisfy all red-black invariants. Low-bit diagnostics
cover parent words ending in 0–3. All links are aligned, acyclic and allocated.
The actual node is 24 bytes: packed parent at 0, right at 8, left at 16.

Native source accesses actual private pointers; compiled readers use matching
fixture addresses. Only trace/result addresses are normalized between arenas,
preserving packed low bits. The source's parent mask and child choices remain
unchanged. Returned fixture addresses do not establish live typed pointer exports.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 35; 53 processed | unrun | unrun |
| One step per entry | admitted; 204 processed | 3,413 | 1,609 |
| Sixteen steps per entry | admitted; 267 processed | 3,413 | 77 |

Both steps and the group have complete named global checks with the
1,000,000-instruction limit unchanged. They use 138/201 BPF slots and
756/1,041 JIT bytes. All **6,826 comparisons and 22,762 ordered reads** match
separate native execution, zero errors. All **3,413 original calls** and their
observation clones match recursive enumeration. All fifty composed sequences
visit each node once and then return NULL in each form.

Native reads independently recover **984 left and 625 right child follows**,
matching every single-step phase count. Right fields are read during descent
only when left is NULL. The 406 sibling descents remain distinct from 1,656
immediate parent returns after a right node and 1,252 returns without a sibling.
There are fifty NULL requests and 49 finished roots. All 1,686 pending prefixes
preserve the result sentinel and read order. Maximum pending returns are 254
versus 15 per request, without truncating work. Done and invalid-phase re-entry
preserve the entire record and source memory.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

There is one depth-1 loop and one shared source latch. Both a non-NULL left
child and the right-child fallback select a child at `.preheader.backedge`
(`rb_next_postorder.bb.6`). Cut its unconditional edge to `.preheader`
(`rb_next_postorder.bb.4`) **after** predecessor/PHI stores, selecting phase 1.
The initial entry from the parent's right-child check remains a normal edge.
NULL request, root completion, immediate parent returns and the leaf exit
remain unchanged. Do not read a right field speculatively when left is non-NULL.

The unchanged record has 15 cells/120 bytes. Cell 0 supplies the node;
1–3 are unused, 4 is phase, 5 is result. Nine demoted cells retain input node,
parent, sibling root, left/right child values, current-node PHI, selected-child
latch PHI, return PHI and the current-node reload. In this measured form those
are cells 6–14 in that order. Existing full-width cells represent pointers;
no encoding is refined.

Phase 0 captures the request and executes parent/sibling selection. Phase 1
resumes at the saved child and reads its left field; it does not reload the
original node's parent or repeat sibling selection. Completion stores the
returned address, sets phase 2 and returns 1. Pending returns 0 with the result
sentinel intact; already done returns 1; NULL record/invalid phase returns 2.
A NULL source node is a valid request completing with a NULL result.
Sixteen finite ordinary calls share an entry and impose no traversal bound.
See the [shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

Cut the shared latch after it has selected the child. Both child choices then
resume through the same header while retaining left preference and early parent
returns. Checking only returned leaves would miss extra right reads or repeated
parent selection; the full read traces check those differences. Composed
successor results also catch skipped or repeated nodes in the postorder sequence.

Live node lifetime, reader synchronization, typed result authority and compiled
runtime entry remain open. No native registration, product change, whole-image
gain or timing is claimed. Next distinct BusyBox candidate:
`tree_contains_unbindable`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv), [sequences](sequences.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-rb-postorder-20261012-preflight/`, `-01/` and
`-02/`. No failed build/guest attempt; `-02` has exact-object named loads only.

```sh
python3 experiments/proto/archive/loops/rb-postorder-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/rb-postorder-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/rb-postorder-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the compressed single-function preflight extraction; `--source`
accepts that selected bitcode in gzip form. Canonical IR, BTF and images are never
copied. Python orchestrates/reports; C++ transforms LLVM and controls libbpf.

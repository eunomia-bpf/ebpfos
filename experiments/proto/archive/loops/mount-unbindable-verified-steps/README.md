# Stop a mount subtree search at the first unbindable mount

## Question

Can the unchanged loop cut admit `tree_contains_unbindable` while preserving
its first-match exit, private flag field and selected subtree boundary?
The postorder prototype listed this next target. Completed WK `163930Z`
records a loop-bound blocker on **three overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking remain pending. No prior unbindable-predicate measurement exists.

The earlier `count_mounts` prototype must walk the whole subtree even after
its count exceeds the budget. This predicate instead returns immediately after
reading a matching flag; it must not read that mount's traversal links.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The source
already inlines `next_mnt`: an outer flag-checking walk and an inner parent
climb. It has no real callee or assembly. C++ observes original reads and
applies the [unchanged generic cut](../integer-parser-verified-steps/shape.cpp).
No source cap, encoding refinement, native registration or new KOperation.

Separate four-vCPU, 1-GiB KVM guests test 600 plans. Native runs the original
and an observation clone. An independent recursive preorder and declared
marked nodes select the expected first match and visit prefix. Compiled
readers use matching private objects. Plans cover NULL roots, 1–512 mounts,
chains, sibling lists, binary trees, combs and reversed siblings. Marked nodes
occur first, in the middle, last, everywhere, or at multiple positions.

All 32 individual private flag bits are tested on 7/128-node trees. Public
`vfsmount.mnt_flags` contains decoy bits. Outside parent and sibling objects
are marked even in every negative plan; they must not be visited. The actual
mount layout is 312 bytes; diagnostic allocations use a 320-byte stride.
Parent, child-list head, sibling link and private flags are at 16, 96, 112 and
264. Public flags are at 48. The source tests private `T_UNBINDABLE`, bit 1.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 50; 136 processed | unrun | unrun |
| One step per entry | admitted; 242 processed | 600 | 49,662 |
| Sixteen steps per entry | admitted; 305 processed | 600 | 2,843 |

Both steps and the group have complete named global checks with the
1,000,000-instruction limit unchanged. They use 164/227 BPF slots and
839/1,124 JIT bytes. All **1,200 comparisons and 268,826 ordered reads** match
separate native execution, zero errors. All **600 original calls** and their
observation clones match the independent flag/preorder model.

185 plans find a match; 375 complete a negative nonempty walk; forty have a
NULL root. All 75 root matches read only the private flag. Every positive
trace ends at the first matching flag, before that mount's child or parent
links. Negative walks exclude the marked outside objects. All public-decoy
plans return zero; only bit 1 matches in the 320 individual-bit plans.

Native reads independently recover **34,515 outer and 15,147 parent
backedges**, matching every single-step phase count. All 52,505 pending
prefixes preserve read order, the result sentinel and source memory. Maximum
pending returns are 1,022 versus 63 per request, without truncating work.
Done and invalid-phase re-entry preserve the complete record and input.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

Cut two taken source backedges after predecessor/PHI stores:

- `.loopexit5` (`tree_contains_unbindable.bb.5`) converts the chosen child or
  sibling link to its containing mount. Its non-NULL edge to `.preheader6`
  (`tree_contains_unbindable.bb.1`) selects phase 1 for the next flag check.
- Original block `14` (`tree_contains_unbindable.bb.4`) detects the end of a
  sibling list and selects the parent. Its edge to `.preheader`
  (`tree_contains_unbindable.bb.3`) selects phase 2 to continue climbing.

The outer loop has depth 1; the parent climb has depth 2. Initial loop entries
remain normal edges. A matching flag returns 1 directly, without reading links
or suspending. The inner root comparison ends the selected subtree with 0;
it occurs before reading that root's outside parent or sibling links.

The unchanged record has 17 cells/136 bytes. Cell 0 supplies the selected root;
1–3 are unused, 4 is phase, 5 is result. Eleven demoted cells retain the
captured root, current mount/climb pointers, child/sibling/parent values,
container pointer, exit PHIs and cross-block header reloads. Existing full-width
cells are reused; no encoding is refined. The i32 Boolean result is zero-extended.

Phase 0 captures the root. Phase 1 reads the next saved mount's flag. Phase 2
resumes at the selected parent and compares it with the same captured root;
it does not repeat flag checks on previously visited ancestors. Completion
stores 0/1, sets phase 3 and returns 1. Pending returns 0 with the result
sentinel intact; already done returns 1; NULL record/invalid phase returns 2.
A NULL source root is valid and completes with result 0. Sixteen finite ordinary
calls share an entry and impose no subtree completion bound. See the
[shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

A subtree predicate must keep its early exit even when the same traversal in
another caller needs full completion. Resume the saved next mount or parent,
retain the original subtree root, and leave the matching exit ahead of all
traversal reads. Flag-field identity also matters: public flags cannot stand in
for the mount's private propagation flags.

Live mount lifetime, reader locking, caller authority and compiled runtime
entry remain open. No product change, whole-image gain or timing is claimed.
Next distinct BusyBox candidate: `find_deepest_state`, subject to WK re-ranking
and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-mount-unbindable-20261013-preflight/`, `-01/`
and `-02/`. No failed build/guest attempt; `-02` has named loads only.

```sh
python3 experiments/proto/archive/loops/mount-unbindable-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/mount-unbindable-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/mount-unbindable-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the compressed single-function preflight extraction; `--source`
accepts selected bitcode in gzip form. Canonical IR, BTF and images are never
copied. Python orchestrates/reports; C++ transforms LLVM and controls libbpf.

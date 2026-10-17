# Resource coverage through three nested loop cuts

## Question

Can the unchanged loop cut admit `__region_intersects` while preserving its
classification of matching resources, coverage by descendants and gaps?
The expiry-conversion prototype listed this target. Completed WK `163930Z`
records a jump-limit rejection on **841 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. The newer native-aware
wave has joined compilation; admission and the updated ranking remain pending.

Existing tree prototypes measure search, balancing or mount traversal. This
body scans resource siblings, searches descendants of an unmatched resource,
and climbs parents to continue that search. Matching descendants can cover
the outer resource's intersection with the query. A gap can produce a mixed
result; undefined memory holes outside listed resources do not count as other
resources. No earlier resource-coverage question was measured.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The selected
body is complete: three loops, scalar local values, no real callee or assembly.
The compiler checks its actual 64-byte resource layout. Its physical interface
already receives the first child pointer plus start, size, flags and descriptor.
C++ adds read observations and applies the existing
[generic cut](../integer-parser-verified-steps/shape.cpp), without changing its
saved-state representation. Compare an uncut control with one or sixteen
finite ordinary step calls per entry. No source work limit is introduced.

Separate four-vCPU, 1-GiB KVM guests test 1,584 immutable trees/queries. The
native guest runs the original body and a read-observation clone; an independent
model collects and unions matching descendant intervals. The compiled guest
compares results, every ordered read prefix and complete input preservation
against native. Pointers are normalized in traces between the two private
arenas; the source images themselves must stay unchanged. Checked private read
adapters establish no live Linux resource pointer or lock authority. No native
function supplies a compiled operation.

Trees include empty roots, up to 499 top-level siblings, eight-child partitions,
chains through depth 256, and multi-level forests. Queries include inclusive
endpoint equality, descriptor wildcards, flag subsets, partial coverage,
coverage gaps and UINT64_MAX endpoints without range wrap or zero sizes.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | 8,193-jump rejection; 91,753 processed | unrun | unrun |
| One step per entry | admitted; 552 processed | 1,584 | 95,127 |
| Sixteen steps per entry | admitted; 615 processed | 1,584 | 5,336 |

The 1,000,000-instruction and jump limits remain unchanged. Complete named
logs check the steps and group independently. Positive objects contain
395/458 BPF slots and 2,172/2,457 JIT bytes. All **3,168 compiled comparisons
and 600,692 ordered source reads** match separate native execution, zero
errors. Original, clone and interval-union model agree on all 1,584 cases:
1,072 disjoint, 309 intersecting and 203 mixed. The source writes no data.

Native link reads independently identify each taken loop edge. Single-step
phase counts match all 28,416 outer-sibling, 36,303 descendant and 30,408 parent
backedges. All 100,463 pending prefixes preserve the input and result sentinel.
Maximum pending returns are 511 versus 31 per request. Done and invalid-phase
controls preserve the complete record and source image.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

Cut only the taken backedges:

- The outer resource's sibling load in `.loopexit4` leads to the outer header
  (original block `10`; renamed `__region_intersects.bb.2`) when non-NULL.
- `.loopexit` carries the selected next descendant to `.preheader2`
  (`__region_intersects.bb.9`). This edge is unconditional after selection.
- Original block `76` carries the parent to `.preheader`
  (`__region_intersects.bb.19`) when it is non-NULL and differs from the outer
  resource. Reaching that boundary keeps the original exit.

The three source loops have depths 1/2/3. Their predecessor stores execute
before pending; exit and early-coverage branches retain their behavior. The
unchanged record has 54 cells/432 bytes: cells 0–3 capture start, size, flags
and descriptor, 4 selects the phase, 5 holds the result, and 48 cells hold
cross-block integers and pointers. Those retain the outer resource and
counters, current descendant/climb pointer, intersection bounds, advanced
coverage cursor, predicates and exit PHIs. Integer loads restore source
widths; no Boolean-only replacement of the counters is made.

Phase 0 captures arguments and enters the source. Phase 1 resumes the next
outer sibling; 2 resumes the selected descendant with the current coverage
cursor; 3 continues climbing with the same outer stopping boundary. It must
not restart either enclosing loop or replay earlier reads. Completion writes
the source result, selects phase 4 and returns 1. Pending returns 0; already
complete returns 1; NULL/invalid phase returns 2. Grouping sixteen ordinary
calls changes entry count without capping traversal. The
[shared description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
gives the exact demotion, nested-header spill and edge-store rules.

## What it teaches

A nested traversal cut must preserve the coverage cursor and both enclosing
counters as well as the current pointer. Matching children that cover only
part of an unmatched resource can leave it mixed; contiguous children covering
its query intersection remove that contribution. Gaps outside defined
resources are treated differently. An interval model checks the answer, while
native reads and edge counts check the actual traversal and resumption.

Live resource lifetimes, reader locking and compiled runtime entry remain open.
No native registration, new KOperation, product change, encoding refinement,
whole-image gain or timing is claimed. Next distinct BusyBox candidate:
`find_uprobe_rcu`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-region-intersects-20261012-preflight/`, `-01/`
and `-02/`. `-01` has execution evidence; `-02` has exact-object named loads.
No compiler or guest attempt failed. The borrowed unused parser main emits
its existing return-type warning; that function is never called here.

```sh
python3 experiments/proto/archive/loops/region-intersects-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/region-intersects-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/region-intersects-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the retained single-function extraction from preflight.
Canonical IR, BTF and images are never copied; Python orchestrates and reports,
while C++ transforms LLVM and controls libbpf. All prototype code remains here.

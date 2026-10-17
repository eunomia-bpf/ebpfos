# A found uprobe returns without final sequence validation

## Question

Can the unchanged loop cut admit `find_uprobe_rcu` while preserving its
immediate positive return, negative retry and already captured search root?
The resource-coverage prototype listed this target. Completed WK `163930Z`
records a loop-bound rejection on **841 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking remain pending.

Earlier clock prototypes validate their samples before completing. Here a
matching node returns immediately. Only an unsuccessful search checks the
sequence again and may retry. No earlier uprobe lookup question was measured.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The body
already contains its key comparison and tree search, with three loops and no
real callee. Reuse the landed PAUSE/compiler-barrier lowering and the
[unchanged generic cut](../integer-parser-verified-steps/shape.cpp). No new
KOperation, retry cap or carried-state representation is introduced.

Separate four-vCPU, 1-GiB KVM guests run 432 plans. A native observation clone
and checked private compiled readers follow identical schedules. The original
body runs separately on each initial and final stable snapshot: 864 calls
checked by an independent linear key model. Original native code retains its
assembly and barriers. No native function supplies a compiled operation.

Plans cover empty and ordered trees through 127 nodes, balanced shapes and
skewed diagnostic chains, inode identity ordering, signed offset keys, odd
sequence waits and failed validations. Both old and new tree objects remain
allocated. Sixty plans publish a matching tree after earlier misses; sixty
publish an alternate matching root just after the source reads the old root.
The latter must finish searching the captured old tree. These are scripted
read schedules, not concurrent Linux writers or a complete RCU test.

Pointer identities are normalized between private arenas. The returned value
is a fixture address represented in the result word; live typed pointer export
and RCU lifetime authority are not established. The actual uprobe layout is
232 bytes, with tree links at 8/16, inode at 128 and signed offset at 168.

## Result

| Form | Admission / processed instructions | Schedule comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 57; 107 processed | unrun | unrun |
| One step per entry | admitted; 813 processed | 432 | 20,643 |
| Sixteen steps per entry | admitted; 874 processed | 432 | 1,140 |

Both steps and the group have complete named global checks, with the
1,000,000-instruction limit unchanged. They contain 349/412 BPF slots and
1,798/2,083 JIT bytes. All **864 compiled schedule comparisons and 81,168
ordered reads** match the separate native observation clone, zero errors.
All **864 original stable calls** match the linear key model. Initial/final
original results differ in 120 plans, retained as separate observations.

There are 237 found and 195 absent schedule results. Each found attempt exits
without an ending sequence read. All sixty root-after-capture publications
return the old matching object and perform zero validations; a fresh original
call on the final image returns the alternate object. All sixty publications
after misses return the newly searchable object. Single steps match 630
negative-retry, 11,502 odd-wait and 8,511 descent edges derived from native
reads. All 21,783 pending prefixes preserve the result sentinel. Maximum
pending returns are 1,421 versus 88 per request, without truncating work.
Done and invalid-phase re-entry preserve the entire record and input image.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

Cut three taken source backedges:

- The unequal validation edge from `.loopexit6` to original block `3`
  (`find_uprobe_rcu.bb.1`) selects phase 1 and starts a new sequence attempt.
- The still-odd edge from `.preheader7` to itself
  (`find_uprobe_rcu.bb.2`) selects phase 2 and continues the wait.
- The non-NULL selected child edge from original block `29` to `.preheader`
  (`find_uprobe_rcu.bb.4`) selects phase 3 and continues that tree search.

The outer loop has depth 1; odd wait and search are separate inner loops at
depth 2. Initial entry into either inner loop is retained. Predecessor stores
precede pending. Matching-key and validated-absence exits remain unchanged.

The unchanged record has 22 cells/176 bytes. Cells 0/1 capture inode identity
and signed offset, 2/3 are unused, 4 selects the phase, 5 holds the result, and
16 cells hold demoted cross-block integers and pointers. They retain captured
arguments, the sampled sequence, current node, comparison values and exit
PHIs. Pointer results convert to the existing full-width fixture result word.
No encoding is refined.

Phase 0 captures the request and enters the source. Phase 1 samples afresh
and reads the current root after obtaining an even sequence. Phase 2 resumes
the wait without replaying earlier reads. Phase 3 resumes at the selected child,
using the same request and captured search; it must not reload the published
root. Positive completion skips validation; validated absence completes with
NULL. Completion sets phase 4 and returns 1; pending returns 0; already done
returns 1; NULL/invalid phase returns 2. Sixteen finite ordinary calls share an
entry. See the [exact shared demotion and resumption rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

A generic retry cut must preserve the source's early exits. Adding final
validation to a found-node path changes its read protocol. Restarting a
suspended tree walk from a new root can change the returned object even when
its key matches. The negative retry instead starts a fresh root lookup. These
behaviors are checked separately from pointer lifetime and writer ordering.

Live RCU scope, object lifetime, typed result authority and compiled runtime
entry remain open. No native registration, product change, new KOperation,
whole-image gain or timing is claimed. Next distinct BusyBox candidate:
`lookup_constant`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-uprobe-find-20261012-preflight/` and `-01/`
through `-03/`. `-01` retains a C++ initializer-type failure before any guest;
`-02` has execution evidence; `-03` has exact-object named loads only.

```sh
python3 experiments/proto/archive/loops/uprobe-find-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/uprobe-find-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/uprobe-find-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the retained single-function extraction from preflight.
Canonical IR, BTF and images are never copied; Python orchestrates and reports,
while C++ transforms LLVM and controls libbpf. All prototype code remains here.

# Resume the earliest eligible deadline task search

## Question

Can the unchanged loop cut admit `pick_earliest_pushable_dl_task`, preserving
candidate order and CPU eligibility while resuming inside its tree successor?
The trace-argument prototype listed this next. Completed WK `163930Z` records
a loop-bound blocker on **841 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking remain pending. Existing READMEs contain no measured filtered
deadline-task search. Earlier tree-successor experiments do not check its
running-task and CPU-affinity filter around the successor's nested loops.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The body
already inlines `rb_next`: there are three loops and no out-of-line callee.
The existing frozen WK assembly pass lowers the memory bit test to a volatile
word read and shift, retaining the compiler memory barriers. It reports one
changed function and zero unmapped instructions. No new lowering, KOperation,
registration, product rule or carried-state representation is introduced.
The original native body retains its actual `btq` instruction. A separate
observation body uses that existing lowering and records ordinary field reads;
its answer is checked against the untouched original before supplying traces.

Separate four-vCPU, 1-GiB KVM guests run 732 requests natively and in both
compiled forms. An independent recursive inorder enumeration selects the first
non-running task whose CPU bit is set. Complete all-black trees of 1, 3, 7,
31 and 63 tasks satisfy red-black balance; left/right/alternating chains are
acyclic ordered-tree diagnostics. Deadlines increase in inorder; the source
uses the tree ordering rather than reading deadlines during this search.

Plans cover no/first/middle/last eligible task, mixed running/affinity filters,
non-Boolean running values, all-other-CPU mask bits, CPUs 0, 1, 31, 32 and 63,
plus explicitly inconsistent empty-root/cache, NULL-cache and marked-empty-node
diagnostics. Packed parent tags 0, 2 and 3 are separate diagnostics. Only
valid indices in this configured 64-bit CPU mask are executed; no index bound
is added to compiled source. Live runqueue updates and scheduling are untested.

C++ checks complete source layouts: task 2,368 bytes, running flag at 52,
mask at 808, pushable node at 960, deadline at 504; runqueue 2,944 bytes,
root at 2,096 and cached first at 2,104; node 24 bytes, packed parent/right/left
at 0/8/16. Source memory uses real private pointers in native execution and
matching fixture addresses in compiled readers. Trace/result normalization
preserves parent low bits and the enclosing-task subtraction.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 77; 94 processed | unrun | unrun |
| One step per entry | admitted; 343 processed | 732 | 14,695 |
| Sixteen steps per entry | admitted; 406 processed | 732 | 700 |

Both returning forms have complete named global checks, with the
1,000,000-instruction limit unchanged. They use 210/273 BPF slots and
1,137/1,422 JIT bytes. The diagnostic map is 206,560 bytes, mostly source
objects and traces. All **1,464 comparisons and 121,256 ordered reads** match
separate native execution, zero errors. All **732 original calls** and
observation calls match independent inorder selection; source bytes stay
unchanged. There are 415 selected tasks and 317 NULL results.

Native traces independently recover **9,136 outer advances**, **2,021 left
continuations** and **3,538 parent continuations**, matching every single-step
phase. Running tasks skip mask reads, including 2,070 visits in the all-running
cohort. All-other-CPU bits do not make a task eligible. Positive selection
returns before reading that node's parent/right fields. Empty root skips the
cache; a marked-empty node skips its right field.

All 15,395 pending prefixes preserve the result sentinel and ordered reads.
Maximum pending returns are 124 versus 7; completion is never truncated.
Done and invalid-phase re-entry preserve the entire record and input image.
The first host layout inspection selected an `rq` forward declaration and
failed; corrected complete-definition inspection and C++ layout checks pass.
[Attempts](attempts.csv) keeps that diagnostic separate from the successful
build/guests and the actual uncut verifier refusal.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This existing dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets are unchanged.
The frozen assembly plugin comes from WK `212637Z`, SHA256
`f706062809b8fd5206cef49d74ec7adc4f570f3eb4e85342a83d3e233dbe898d`.

## Exact compiler shape for U

Cut these three taken source backedges, after predecessor/PHI stores:

- `rb_next.exit` (`pick_earliest_pushable_dl_task.bb.9`) selects a non-NULL
  successor and enters `.preheader4` (`.bb.2`), phase 1. NULL completes.
- `.preheader2` (`.bb.6`) reads a non-NULL left child and returns to itself,
  phase 2. A NULL left field finishes descent at the current node.
- Original parent-comparison block `37`, block `43` after existing bit-test
  lowering (`.bb.8`), finds that current is the parent's right child and
  enters `.preheader` (`.bb.7`), phase 3. A NULL parent finishes with NULL;
  a left-child relationship finishes at that parent.

The outer loop is depth 1; both successor loops are depth 2. Phase 1 resumes
eligibility at the saved successor. Phase 2 resumes left descent at the saved
left child; phase 3 resumes ascent with the saved parent as current. Neither
nested resumption retests candidate eligibility or restarts successor selection.
The packed-parent mask and repeated source parent reads remain intact. The
volatile root check and cached-first capture are prefix operations and do not
repeat. A positive filter returns the enclosing task, node minus 960 bytes.

The unchanged record has **22 cells/176 bytes**. Cells 0/1 supply runqueue
pointer and CPU's low 32 bits; 2/3 are unused; 4 is phase; 5 is answer. Sixteen
full-width cells retain demoted cross-block values, PHIs and exit values:
captured arguments, CPU index, cached/current/successor nodes, right/left child,
packed/masked parent values, ascent cursor and returned enclosing address.
No carried-state encoding is refined.

Phase 0 captures the request. Dispatch resumes a saved header. Completion
stores the address, sets phase 4 and returns 1. Pending returns 0; already
done returns 1; NULL/invalid record returns 2. Sixteen finite ordinary calls
share an entry and impose no traversal completion bound.

## What it teaches

A filtered successor search needs separate resumption points for the next
candidate and for work inside its successor. Conflating them can retest a
candidate or skip part of descent/ascent. Returned addresses alone would miss
speculative affinity reads on running tasks or repeated prefix reads; complete
ordered traces check those differences.

Private stable objects do not establish live runqueue locking, task/node
lifetime, CPU argument contracts, typed field/result authority or compiled
runtime entry. No whole-image gain, BusyBox execution or timing is claimed.
Next distinct allocator-path candidate: `bitmap_find_next_zero_area_off`,
subject to re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native](native.csv), [coverage](coverage.csv), [native edges](native-edges.csv),
[boundaries](boundaries.csv), [attempts](attempts.csv), [priority](priority.csv).
Compressed raw: `results/proto-deadline-pushable-20261013-preflight/` and `-01/`.

```sh
python3 experiments/proto/archive/loops/deadline-pushable-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/deadline-pushable-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reuses the compressed selected extraction and frozen existing
assembly plugin. Canonical IR/BTF/images are never copied. Python orchestrates
and reports; C++ transforms LLVM and controls libbpf. Expanded work is removed;
compressed evidence stays untracked.

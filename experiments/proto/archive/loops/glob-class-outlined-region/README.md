# Outline one finite span of a glob character class

## Question

Does outlining a finite block region with several exits reduce proof work
for `glob_match_str` after its three loops have been split into verified
steps? This is a new outlining question. The [earlier prototype](../glob-match-verified-steps/README.md)
already measured those loop cuts; they are the control here.

WK's `184705Z` BusyBox worklist records this parser as `verifier_limit` on
841 overlapping paths ([selection](priority.csv)). WK's current leading
blockers and next-layer functions already have basic-cut measurements.
Existing prototype READMEs were checked before selecting this question.
This experiment claims no change in WK compilation or closure totals.

## Setup

Extract only the actual three-argument canonical `glob_match_str` body,
from `kernel/lib/glob.c`, using LLVM 18.1.3. It has no source callees,
globals or assembly to replace. C++ [shape.cpp](shape.cpp) clones it, replaces
its byte loads with the private checked reader, and runs the unchanged
[generic saved-value cut](../integer-parser-verified-steps/shape.cpp).
Variant 2 then outlines the existing class-span region; variant 1 retains it
in the step. Variant 0 retains the original loops through the same reader.
Every accepted variant makes **one** ordinary call to the step per entry.
The raw controller's inherited `quantum` column is a variant identifier,
not a number of calls.

Run the unmodified native body and a byte-observation clone in one KVM guest.
A separate KVM guest loads and executes the BPF forms. The same 2,394
fixtures cover all 64 Linux glob test cases in bounded/unbounded text modes,
escaped bytes 1–255, high-byte ranges and complements, stars, backtracking,
classes through 1,024 spans, malformed classes, empty strings, embedded NUL
and bounded ends. Every source read is compared in order against native;
inputs and pending, done and invalid-entry behavior are checked. There is
no semantic iteration cap: the external diagnostic guard reports failure
if a fixture does not complete.

The borrowed image is Linux 7.1.8 #6, built with Ubuntu Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the project's approved generic typed-store and compiled-global
argument extensions. The verifier's analyses and budgets are unchanged;
this is not a pristine upstream image. Four vCPUs, 1 GiB, BPF v3, syscall
entry. No product code, native-set registration or KOperation is added.

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes | Pending returns |
|---|---|---:|---:|---:|---:|
| Original loops | refuses at 8,193 jumps | 221,196 | — | — | — |
| Three cuts, class span in the step | accepted | 737 | 541 | 3,190 | 38,984 |
| Same cuts, outlined class span | accepted | 781 | 557 | 3,303 | 38,984 |

All **2,394 native calls and 4,788 native/BPF comparisons pass**, zero
errors. The two compiled forms preserve 168,654 ordered byte reads and
82,756 pending/completed snapshots: 41,378 corresponding records compare
equal across all 256 backing words and eight controls. The active record
stays **98 words / 784 bytes**; its unused tail remains zero. Source answers,
read traces and backedge counts come from separate native execution. The
internal 92 spill words are compared between compiled forms, not independently
modeled from native. Both forms retain 28,806 token, 2,864 repeated-star and
7,314 class-span pending returns; maximum pending per fixture is 3,633.

Both step functions and both readers receive named independent verification;
variant 2 also has a named independent `glob_class_span` check. The instruction
budget stays 1,000,000. All accepted functions have zero backend stack bytes;
the diagnostic map remains 403,520 bytes. This is a **negative optimization
result**: outlining increases proof work by 44, code by 16 BPF slots and JIT
code by 113 bytes. Runtime timing was not measured.

## Exact transformation for U

Label source blocks before cloning. First demote cross-block SSA values and
PHIs into the existing full-width record and split all three taken backedges:

| Phase | Original edge | Saved progress and resumption |
|---|---|---|
| 1 | `bb.21 -> bb.1` | Save selected pattern/text cursors and last-star pattern/text retry cursors. Resume the token header and recompute text-end eligibility. |
| 2 | `bb.6 -> bb.2` | After a non-NUL star lookahead, save its successor and retry pointers, current text and enclosing text-read eligibility. Resume the repeated-star header; retain the source's distinct token reread. |
| 3 | `bb.13 -> bb.9` | Finish one span, accumulate its match result, retain the already loaded next-span byte and advance its cursor. Resume with the saved text byte, inversion flag, pattern/retry cursors and those class values. |

All block names have prefix `glob_match_str.`. The generic cut also retains
predecessor stores for exit PHIs, including stores on untaken exit arms.
Source completion writes result word 5, phase 4 and returns 1; suspension
writes phase 1/2/3 and returns 0. Invalid entries return 2.

**After** these cuts, select the single-entry acyclic region `bb.9` through
`bb.13`: five blocks, 169 LLVM instructions. It scans one class span and its
range lookahead. All its incoming/outgoing scalar values have already been
stored in the record. Its two external entries are `bb.8` (initial class
setup) and the phase-3 dispatch; both target `bb.9`.

Create external, default-visibility, non-inline
`u64 glob_class_span(parser_state *state)`, with the same 784-byte record
type. It guards NULL, returning selector 0, then rematerializes only constant
record-cell addresses. Clone the five blocks with their instructions,
loads, stores and read-call order unchanged. Replace each outgoing edge by
a return of its destination's selector:

| Selector | Caller destination | State already saved by the original predecessor |
|---|---|---|
| 1 | `bb.17` | Malformed-class literal fallback: cells 65–70 retain the text byte, enclosing retry/pattern cursors and literal `[` byte. Both zero initial span and zero range endpoint keep this exit. |
| 2 | `bb.14` | Closing bracket: cells 53/54 carry updated match and cursor; caller performs the original inversion test and token/backtracking branch. |
| 3 | Existing phase-3 pending block | Cells 47/48/49 carry accumulated match, advanced cursor and prefetched next byte. Caller writes phase 3 and returns pending. |

Replace the region in the step by an ordinary call followed by a selector
switch to **all three** original destinations. Its default returns invalid;
no source destination is dropped. Initial entry and phase-3 resumption both
use this call. The helper finishes before the caller suspends; it owns no
additional resume phase, second record or aggregate return value. On the
next entry the caller dispatches phase 3 back through the helper.

The record remains cells 0–5 for arguments/control, 24 cross-block values,
49 PHIs and 19 generic reload spills. Cells 1/2/3 hold pattern/text/optional
end; 4 phase; 5 result. Cells 42–46 and reloads 83–87 retain enclosing class
context; 47–49 the next class iteration; 50–52 the selected next byte, cursor
and range upper endpoint; 88–90 are class-header reload spills. Cells 19–24
retain span lookahead and updated match/cursor. All cells are 64 bits;
narrow source values keep the existing zero-extension/truncation scheme.
No state is compacted or omitted. [saved-values.csv](saved-values.csv)
records every cell and original PHI input; [source-values.csv](source-values.csv)
records source expressions. [region.csv](region.csv) and
[region-record-accesses.csv](region-record-accesses.csv) give all 39 reads and
35 stores by block, physical word and order in both forms.

The C++ outline rejects extra entries, remaining loops, undemoted PHIs,
unspilled live outputs and external values other than constant record-cell
addresses. A compiler integration should select regions from the graph;
the block names here only choose this experimental region. Preserve nullable
argument checks, actual function/BTF visibility and call-site debug metadata.
The memory proof here uses private immutable strings and a checked reader.
Live pointer bounds, lifetimes, typed saved pointers, locking and compiled
runtime re-entry remain separate compiler obligations.

## What it teaches

A finite region with several exits can share the loop-cut record and return
only an exit selector. This preserves the exact cut positions and avoids
another saved-state interface. On this parser, however, it adds verification
and code cost. The three cuts already make proof possible; outlining this
small span should not become a default complexity optimization for it.

Reproduce: `python3 experiments/proto/archive/loops/glob-class-outlined-region/run.py --out results/<new-run>`,
then `python3 experiments/proto/archive/loops/glob-class-outlined-region/extract.py --raw results/<new-run>`.
[Short analysis](analysis.md), [measurements](measurements.csv),
[exits](region-exits.csv), [records](records.csv), [cases](cases.csv),
[native results](native.csv), [boundaries](boundaries.csv) and
[attempts](attempts.csv) retain the extract. Python only orchestrates and
reports; the transformation and execution controller are C++.

# Use exact inner bounds before choosing loop cuts

## Question

For Linux `sha256_blocks_generic`, can expanding its fixed inner loops reduce
the saved state and number of returns needed by separately verified steps?

WK `221458Z` records `verifier_limit` on 841 overlapping BusyBox closures.
Current STATUS blockers/next layer, the BusyBox worklist, existing prototype
READMEs and U's SHA reports were checked first. The earlier
[SHA prototype](../sha256-blocks-verified-steps/README.md) already measured
cutting all four loops. That is this experiment's control. The new question
is **which fixed inner loops to expand before cutting**, not another claim
to have discovered the four cuts. The historical path count supplies no
expected admission gain.

## Setup

C++ operates on the complete selected canonical LLVM body. LLVM scalar
evolution proves exact trip counts: input loading visits twice, schedule
expansion six times, and the eight-round body eight times. Only selected
inner loops with these exact constant counts are fully expanded. The outer
input-block loop retains its original positive-count contract and decrement;
no guessed block count, zero-count return or total work cap is introduced.

Before expansion, form **loop-closed SSA for the selected loop** and preserve
it during LLVM `UnrollLoop`. This puts every value used outside the loop in
an exit PHI so its last iteration supplies the result. Cleanup then removes
the straight-line PHIs. The initial failed construction omitted this step;
its admitted output was wrong. The failure is retained below.

Variants are 0 = uncut control, 1 = all four cuts, 2 = expand all three inner
loops then cut only the outer loop, and 3 = expand loading/expansion but retain
a round-loop cut. These IDs are labels, not step budgets. All transformations
use the existing conservative C++ back-edge cut and checked private accessors.
The source's 256-byte schedule, constant table, byte swaps, arithmetic, initial
chaining reads, eight final chaining stores, both schedule zeroings and final
memory barrier remain. No memory-copy compiler rule is changed.

Original native source and compiled BPF run in separate four-vCPU KVM guests
using the existing WK `093522Z` image: Linux 7.1.8 #6, LLVM/LLD 18.1.3,
SHA-256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the already approved generic checker extensions; normal verifier
analyses, limits and JIT are unchanged. It differs from the historical full
run's image and latest scoped WK image. Native source has its actual local
schedule; an observed clone exposes private scratch and supplies the memory
history after matching the original. A third guest checks the fully expanded
native clone against the original after the SSA repair. There is no executed
BusyBox closure or live kernel SHA object in this fixture.

The same 40 inputs cover 1/2/3/7/17 blocks, zero/mixed messages, twenty
unaligned inputs and ten state/input aliases. They contain complete SHA-256
padding. The report checks native digests against `hashlib`, all intermediate
schedule/chaining values against a separate serial-round calculation, and
each read against memory at that point. Source initial chaining reads stay
before the outer loop, including in alias cases.

## Exact successful shape for U: variant 3

After fully expanding the two- and six-visit loops, two loops remain:

| Phase | Taken edge to cut | State copied before pending | Resume |
| --- | --- | --- | --- |
| 1 | Original `sha256_blocks_generic.bb.5 -> bb.1`, now through `source.edge.1` | After all eight chaining stores and count decrement, compute next data pointer into 42; copy 40→43, 39→44, 38→45, 37→46, 36→47, 35→48, 34→49, 33→50, 42→51, 41→52 | Start `bb.1` with next block's chaining sums, data cursor and count; rebuild its complete schedule |
| 2 | Original `bb.4 -> bb.4`, now through `source.edge.4` | After eight rounds and the source continuation decision, compute next round index into 32; copy 32→53, 31→54, 29→55, 27→56, 25→57, 30→58, 28→59, 26→60, 24→61 | Start `bb.4` with the saved round index and a..h; retain the completed schedule and block-initial chaining values |

All `bb.N` names have the `sha256_blocks_generic.` prefix. The generic cut
renumbers the remaining round loop to **phase 2**, while its source-history
marker remains **4**. Markers 2 and 3 still describe original inner edges in
the expanded code; they no longer cause pending returns. Do not confuse
source marker numbers with continuation phases.

Both cuts occur only on the source's taken continuation edge. All PHI copies
precede the phase store and pending return (status 0). The last round group
and last input block complete without taking their respective cut. Source
completion clears the schedule, performs the original barrier, stores the
void-result token 0 in word 5, sets phase 3 and returns complete (1).
Phase 3 re-entry changes nothing; phase 99 returns invalid (2) unchanged.
Pending retains the result sentinel. The controller's 65,536-entry guard is
diagnostic, not a source bound.

Phase 0 captures arguments, initializes the schedule and samples the eight
initial chaining words once. Neither resumed phase repeats this prefix.
Phase 2 also skips loading/expanding the schedule; replaying those stores
would change the source history. Chaining stores occur only after all 64
rounds, never at a pending round boundary.

The unchanged conservative spill rule retains **73 eight-byte words / 584
bytes**, plus the separate 256-byte schedule. Values retain original i32/i64
widths through truncation and zero extension; no encoding or slot sharing
is introduced:

| Words | Saved values |
| --- | --- |
| 0–2 | State pointer, data pointer, positive block count |
| 3 | Unused |
| 4–5 | Phase and completed token/sentinel |
| 6–8 | Captured argument copies |
| 9–15 | Addresses of state words H[1] through H[7] |
| 16–23 | Initial H[0] through H[7] samples |
| 24–31 | After-eight-round h,d,g,c,f,b,e,a |
| 32 | Next round index, assigned on the taken round edge |
| 33–40 | Completed block's feed-forward H[0] through H[7] sums |
| 41–42 | Decremented block count and next data pointer |
| 43–50 | Outer PHIs H[7] through H[0] |
| 51–52 | Outer data-cursor and remaining-count PHIs |
| 53 | Round-index PHI |
| 54–61 | Round a..h PHIs |
| 62–63 | Current block's remaining-count/data-cursor reloads |
| 64–71 | Current block's initial H[0] through H[7] reloads |
| 72 | Current round-index reload, before its increment |

[saved-state.csv](saved-state.csv) maps every definition for all three planned
cut layouts; [boundaries.csv](boundaries.csv) records the exact assignments.
[source-bounds.csv](source-bounds.csv) records the source-proved trip counts.
The failed variant 2's 45-word layout is a build result, not an admitted or
executed continuation. The diagnostic map is 256,416 bytes including excess
frame/input/history capacity; it is not continuation size.

## Result

| Form | Outcome / verifier work | Scalar record | BPF slots | JIT bytes | Pending returns |
| --- | --- | ---: | ---: | ---: | ---: |
| Uncut | Rejects at 1,000,001 instructions | — | — | — | — |
| Four cuts | Accepts; 2,331 | 736 B | 2,074 | 8,617 | 3,320 |
| Expand all inner loops; outer cut | Backend exceeds 512-byte stack limit; no verifier load | 360 B planned | — | — | — |
| Expand loading/schedule; two cuts | Accepts; 4,122 | 584 B | 3,980 | 14,643 | 1,880 |

The verifier work limit remains 1,000,000. The two admitted step functions
and their real private access helpers receive independent global checks.
The step's backend stack falls from 192 to 72 bytes in the successful new
form. Expanding the round loop correctly instead exceeds the unchanged stack
limit; the backend's suggestion to raise it is not used.

All **40 original cases / 80 compiled comparisons match**, zero errors.
The report independently checks all **157,680 compiled events**, final
8,192-byte inputs and all pending input prefixes. It checks all 128 captured
words at each of the **1,880 new-form pending returns**, including unused
words. The control's 3,320 records receive the common argument/phase/sentinel
check, not a full per-spill model. The extra 40 expanded-native controls
match the original and its entire observed history after the SSA repair.
Completion and invalid re-entry pass too. No timing comparison is claimed.

The first construction passed LLVM verification and BPF admission but used
round results from the first of eight groups at the exit. All 40 full-expansion
cases disagreed, with 560 reported trace/image error counts. Independent
native expansion reproduced the error: the first differing event was the
first chaining store, event 329, whose value equaled the eight-round sum.
[negative-controls.csv](negative-controls.csv) retains all forty examples.
This is a compiler-construction error; no backend or checker defect is claimed.
The corrected complete expansion matches native but fails BPF stack emission.

## What it teaches

Exact source bounds can remove some continuation boundaries without expanding
every inner loop. Here the successful choice saves 152 scalar bytes and 1,440
pending returns, while adding 1,791 processed instructions and 6,026 JIT bytes.
U can select expansion using both saved state and emitted proof/stack/code
cost. LLVM-valid SSA and verifier admission alone do not establish preservation
of the source's last-iteration result.

These are private objects and scalar address encodings. Live typed bounds,
object authority/lifetime, invocation-private scratch and a legal compiled
runtime resume remain open. There is zero original WK admission or BusyBox
closure credit. No product change, native declaration, KOperation, changed
verifier budget or whole-image batch is included.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native results](native.csv), [coverage](coverage.csv), [attempts](attempts.csv).
All four raw attempts are compressed under
`results/proto-sha256-inner-bounds-20261014-01/` through `-04/`;
canonical IR/BTF/images are reused in place. C++ transforms IR and controls
libbpf's C API; Python only orchestrates and reports.

```sh
python3 experiments/proto/archive/loops/sha256-inner-source-bounds/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/<fresh>
# Include the historical negative-control audit for this publication:
python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/proto-sha256-inner-bounds-20261014-04 --negative-raw results/proto-sha256-inner-bounds-20261014-02
```

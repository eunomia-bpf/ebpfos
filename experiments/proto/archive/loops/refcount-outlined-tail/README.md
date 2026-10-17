# Reference acquisition: outline the exit tail after cutting retries

## Question

For the complete Linux `refcount_inc_not_zero`, does moving the saturation
and Boolean-return tail into a separately verified function reduce proof
work after the retry loop has been split?

WK `221458Z` records `verifier_limit` on 841 overlapping BusyBox closures.
Current WK STATUS, its next layer, the older BusyBox worklist and the existing
prototype READMEs were checked first. The acquisition loop itself was already
measured through [kobject acquisition](../kobject-get-verified-steps/README.md).
This experiment compares **the same cut with and without exit-tail outlining**;
it does not count another measurement of that acquisition loop as a new rule.
The historical path count selects the body, not an expected admission gain.

## Setup

The input is the complete selected LLVM body from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, extracted in place.
`shape.cpp` performs the transformations in C++. It uses the existing MC pass
for the source LOCK CMPXCHG32 instruction and the existing generic back-edge
cut. The checked fixture uses the standard BPF 32-bit compare/exchange
instruction; it adds no native entry or KOperation. Python only builds, runs
KVM, and extracts the report.

Two separate four-vCPU KVM boots use the existing WK `093522Z` checker image:
Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic typed-pointer/global-function
extensions; verifier analyses and limits are unchanged. This image differs
from the historical full-run image. The native guest process executes the
original extracted Linux body, with its real volatile read/store and actual
LOCK CMPXCHG32. Only the external calling convention and a zero-instruction
exchange label are added. Ptrace stages interfering count writes immediately
before the instruction, checks its expected operand, and reads the entire
final input. A native observed clone retains those source memory operations
and supplies the access/edge history after matching the original. The other
guest loads and runs the compiled forms through the kernel verifier and JIT.
These are private count objects, not live kernel references or a BusyBox run.

There are 540 inputs: ten initial words (zero, ordinary values, signed
boundaries, the saturation value and wrapping values), six failure schedules
(0, 1, 2, 7, 17, 31), three interfering-write patterns, and addresses at byte
0, 4 and 128. Address 4 checks four-byte-only alignment and unchanged neighbors.
One pattern makes the last failed observation zero; another flips the sign
bit. The entire 1,024-byte input is compared, not only the count.

## Exact transformation for U

The original blocks, renamed only to make the report readable, are:

| Original block | Report name | Role |
| --- | --- | --- |
| entry `%1` | `refcount.bb.0` | One volatile i32 load; zero exits |
| `.preheader` | `refcount.bb.1` | Expected-word PHI, wrapping increment and exchange |
| `%10` | `refcount.bb.2` | A failed exchange exits if its returned word is zero |
| `.loopexit` | `refcount.bb.3` | Select exit old word and test saturation |
| `%17` | `refcount.bb.4` | Volatile i32 saturation store |
| `%18` | `refcount.bb.5` | Return whether the selected old word is nonzero |

**Cut:** split only `%10 -> .preheader`, after the exchange has failed and its
returned word has been tested nonzero. `source.edge.1` logs that source edge,
copies the returned old i32 into the header-PHI slot, writes phase 1 and
returns pending. Initial zero, failed-observed zero and successful exchange
all finish within the current step. No saturation store is moved before the
exchange outcome. No attempt count is a source bound.

**Saved record:** all words are eight bytes; source i32 values are zero-extended
when saved and truncated back on use. This deliberately uses the existing
simple all-cross-block-value spill rule, not minimum liveness.

| Word | Value |
| --- | --- |
| 0 | Count argument, represented by a private fixture scalar address |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Boolean result; a sentinel remains until completion |
| 6 | Captured count address |
| 7 | Initial volatile i32 read |
| 8 | Most recent exchange's observed i32 |
| 9 | Retry PHI: word 7 on initial entry; word 8 copied before pending |
| 10 | Exit PHI: zero on either zero exit; expected word on success |
| 11 | Inline form only: exit-PHI copy used across the saturation/return blocks |

The inline record is 12 words/96 bytes; outlining removes word 11, giving
11 words/88 bytes. The fixed diagnostic backing map still reserves 128 frame
words and is unchanged in size. All 32 captured words, including unused words,
are checked at every pending return.

**Resume:** phase 1 branches directly to `.preheader`, loads expected from
word 9, computes `expected + 1` modulo 2^32 and performs the next exchange at
the captured address. It does not repeat the initial volatile read. Another
failed nonzero observation overwrites word 9 before pending. Failed zero goes
to the exit with selected old = 0; a successful exchange uses its expected
word as selected old. This predecessor choice is preserved before outlining.
Phase 2 re-entry returns complete without access; an invalid phase returns 2
without changing the record. Pending/complete statuses are 0/1.

**Outline:** keep the common exit PHI in `refcount.bb.3`. Clone its remaining
instructions plus `refcount.bb.4` and `refcount.bb.5` into ordinary global
`refcount_finish(i64 count_address, i32 selected_old) -> i64`. Its body retains
wrapping `selected_old + 1`, the signed test of
`selected_old | (selected_old + 1)`, the conditional volatile saturation store
`0xc0000000`, and `selected_old != 0`. It returns the zero-extended Boolean;
the caller truncates to the original i1 before step completion. The helper
has `noinline` and a matching two-scalar BTF prototype. Its source region has
one entry and no exit other than return. It uses no continuation of its own.
The verifier explicitly proves this helper independently for arbitrary scalar
arguments; checked private accessors validate all scalar offsets.

Variant IDs are 0 = uncut/inline, 1 = one step/inline, 2 = one step/outlined,
and 16 = up to sixteen ordinary calls of the outlined step per entry. **ID 2
means one step, not two.** Grouping has an early return on completion and does
not change the saved record or introduce a source retry limit. The controller's
4,096-entry diagnostic timeout is not a Linux bound.

## Result

| Form | Verifier work | BPF slots | JIT bytes | Record bytes |
| --- | ---: | ---: | ---: | ---: |
| Uncut, inline | rejects: infinite loop; 39 | — | — | 48 |
| One step, inline | 746 | 481 | 2,384 | 96 |
| One step, outlined | 754 | 482 | 2,403 | 88 |
| Sixteen steps, outlined | 807 | 545 | 2,681 | 88 |

Every log reports the unchanged 1,000,000-instruction work limit. The selected
historical failure is complexity; this fixture's uncut form instead reaches
an explicit infinite-loop rejection. Outlining alone was not tested.

All 540 original native executions and 1,620 compiled comparisons match,
with zero errors. The independent report reconstructs all 76,257 compiled
events, full final input images and 9,288 pending records. Each one-step form
has 4,563 pending returns; the sixteen-call form has 162. Native coverage
includes 135 failed-observed-zero exits, 120 saturation stores, 12 wrapping
successful increments, 24 successful increments crossing the sign boundary,
and 1,716 failed observations changing sign. Completion and invalid-phase
re-entry, access bounds, atomic operands and pending result sentinels pass.
No workload timing claim is made.

## What it teaches

The retry cut makes each checked invocation acyclic. There is no finite source
bound to recover when an interfering writer can keep changing the count;
repeated invocation need not terminate under infinite interference. This
experiment proves admission of the finite steps and tests finite executions,
not termination of an arbitrary sequence of retries.

Outlining this small tail saves one spill but **increases** verifier work by
8, BPF slots by 1 and JIT bytes by 19. U should preserve the exit-PHI selection
when outlining, and should measure whether the extracted region is large
enough to justify its call/prototype cost. This tail does not justify an
unconditional outlining rule. The private scalar addresses do not establish
real pointer ownership, lifetime, typed-field authority or a legal live
continuation. Runtime scheduling, simultaneous SMP, live callers and WK
acceptance remain open; original admission/replacement credit is zero.

Run `python3 experiments/proto/archive/loops/refcount-outlined-tail/run.py --out results/<new>`
then `python3 experiments/proto/archive/loops/refcount-outlined-tail/extract.py --raw results/<new>`.
The default source is the retained compressed single-function preflight;
`--source` accepts a replacement extraction. No canonical IR, BTF or image is
copied. [Analysis](analysis.md) cites every preflight and attempt;
[measurements](measurements.csv), [saved state](saved-state.csv),
[boundaries](boundaries.csv) and [outlining](outlining.csv) record the handoff.

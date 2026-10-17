# Resume a performance-event lookup without moving its CPU reads

**Question.** Can the unchanged generic loop cut admit Linux
`exclusive_event_installable`, preserving the nonexclusive-unit shortcut,
unit identity test and CPU equality/`-1` wildcard conflict rule? WK `140427Z`
records this loop-bound failure on **841 overlapping BusyBox paths**.
No existing prototype README measures this function. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 body. Its matching helper
is already inlined; there is no external callee or selected assembly. Reuse
the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB native/eBPF KVM guests execute 2,083 plans: seven
capability masks, seven CPU values including `-1`, `-2`, minimum/maximum signed
integers; equal/distinct/NULL candidate unit pointers; empty lists and NULL
contexts behind the nonexclusive shortcut; lists through 257 events;
first/middle/last conflicts; and lists containing the queried event itself.
Original and observed native results match an independent conflict model.
Full source layouts are retained, with list entries at scattered addresses.
All source bytes are checked for preservation.

**Result.** Unsplit rejects its loop at instruction 59 after 122 processed
instructions. Step and grouped form admit independently with the instruction
limit unchanged at 1,000,000. All **4,166 compiled comparisons** preserve results,
**229,436 ordered reads** and complete source bytes, zero errors. Every pending
prefix matches native with the result sentinel unpublished. Done and invalid
phases leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 178 / 940 | 235 / 18 | 36,909 |
| 16 | 241 / 1,225 | 291 / 25 | 2,245 |

Both retain ten conservative full-width spills in a 128-byte record. The
encoding is unchanged. The private map also holds original-layout source
objects and ordered observations. No timing improvement is inferred.

**What it teaches.** Cache the sampled query unit, list-head address and query
CPU **address**, while retaining the CPU **reads** inside each matching-unit
iteration. The source reads candidate CPU first, then query CPU. A cut must
not cache an earlier CPU value or move that read before unit identity. Only
`-1` is the wildcard: other negative values participate in ordinary equality.
Distinct unit pointers with identical capability bytes still do not conflict.

## Exact compiler shape for U

There is one conditional backedge in the retained `PRE_CUT` listing:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `exclusive_event_installable.bb.5` → `exclusive_event_installable.bb.3` | `%43` is the already loaded next event pointer, checked unequal to list head `%17`. Assign it to current-event PHI `%23`. Preserve sampled query unit `%10`, list head `%17` and query CPU address `%22`. | Read the saved next event's unit. If it equals the sampled query unit, read candidate CPU then query CPU again and apply the original conflict test. Do not repeat the preceding next-link read or unit capability read. |

Entry captures query-event/context arguments, samples `event->pmu` once and
reads that unit's capabilities. Without bit `0x10`, the original body completes
true without reading the context, list or CPU fields. Otherwise it computes
`&ctx->event_list`, reads the first pointer and returns true for an empty list.
A nonempty list computes the query CPU address before entering the header.
The header reads the current event's unit. A distinct or NULL candidate unit
reaches advancement without CPU reads. Equal units read the current CPU and
then the query CPU as 32-bit values. Equality, candidate `-1` or query `-1`
completes false, before reading this event's next link. Other routes read that
link. Equality with the head completes true; only a non-head next pointer
returns pending. The `event_entry` field is at offset zero, so the link and
enclosing event share an address; no container subtraction is needed here.

The shared cut stores predecessor PHI values before pending. Its exact cells,
using `PRE_CUT` value numbers, are:

| Record word | Saved value |
|---:|---|
| 6 / 7 | Original query event `%3`; original context `%6`. |
| 8 / 9 | Sampled query unit `%10`; list-head address `%17`. |
| 10 | First event pointer `%20`. |
| 11 | Query CPU field address `%22`, not a sampled CPU value. |
| 12 | Already advanced next event `%43`. |
| 13 / 14 | Current-event PHI `%23`; final boolean PHI `%45`. |
| 15 | Cross-block copy of the demoted current-event PHI, preserving the event used by CPU and next-link blocks. |

Words 0–1 hold initial arguments; word 4 selects entry (0), the saved header
(1), or complete (2). Word 5 publishes the original boolean only at
`exclusive_event_installable.bb.6`. Status is pending 0, complete 1, invalid
phase/null record 2. The wrapper calls at most sixteen finite steps and stops
on completion; there is no event-count cap. An independent native-history
parser recovers **36,909 taken backedges** and reproduces both forms' pending
counts. A 257-event complete walk returns pending 256 times in the single-step
form. [Boundary](boundaries.csv).

Source layout checks cover 1,304-byte `perf_event` (`event_entry` 0, `pmu` 152,
`cpu` 668), 240-byte `perf_event_context` (`event_list` 80), and 320-byte `pmu`
(`capabilities` 92). Pointer reads normalize between native addresses and
private eBPF source objects. Both distinct units have identical capability
bytes to keep pointer identity separate from field equality.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-perf-exclusive-20261013-01/`. The preceding host-only scoped
inspection under `results/proto-perf-exclusive-inspect-20261013/` retains a
missing-helper-definition refusal followed by the corrected one-member scope.
Neither inspection attempt ran KVM.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Private checked reads leave context mutex/list lifetime, concurrent
event/CPU changes, typed authority and same-context compiled re-entry open.
NULL candidate units and extreme CPU values are source diagnostics, not
live-event validity claims. No product edit, original WK gain, native-set
entry, KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/perf-exclusive-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/perf-exclusive-verified-steps/extract.py --raw results/<fresh-run>
```

`--wk-report` selects a completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.

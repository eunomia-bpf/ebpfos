# NULL checks on lowered per-CPU address operands

## Question

Does a NULL check at the address consumed by a lowered per-CPU increment or
decrement admit the29 tracing bodies exposed by the real-global word check?
This is the next part of the827-function explicit-check hedge.

## Setup

Use the same frozen WK032528Z compiler/image and562 compiled scheduler source
units as the [paired census](../sched-explicit-checks/README.md), following
the [word-bound check](../sched-global-word-checks/README.md). The C++
[transformation](check.cpp) recognizes an existing per-CPU RMW descriptor and
its checked operand footprint. If address argument0 is a loaded pointer,
insert `if (address == NULL) fail` immediately before the operation. Keep
that same pointer, its BTF/per-CPU tags, original source writes and operation.
One check covers subsequent uses of the same value dominated by its success
path. There is no new state, frame, continuation, type assertion or lifetime.

Failure is the image's existing terminal UD2 operation. This is an admission
experiment, not a recoverable Linux error policy. It does not establish that
the failure is unreachable under BusyBox. No original scheduler function is
executed or replaced here.

## Result

**217/827 original bodies admit;0 gains and0 losses versus the word-check
form.** All29 changed tracing bodies advance through the NULL check and then
reject the opaque argument to a native tracepoint call. Across the full hedge,
this is99 gains over the118-body proof control, and8 over WK's209-body
checked checkpoint. There are182 independent rejections,163 bodies not reached
and265 compiler refusals. All562 compiled units were inspected;29 change,
affecting120 linked roots. There are115 fresh ordinary KVM loads in two groups;
five roots retain missing-provider failures. Whole-program witnesses are reused
only for the442 unaffected roots.

The [complete table](functions.csv) retains all827 originals, including compiler
refusals and bodies not reached by the verifier. [Counts](counts.csv),
[function classes](function-kinds.csv), [sites](sites.csv),
[fresh loads](new-loads.csv), [remaining failures](failure-classes.csv).
Three [host controls](host-controls.csv) inspect the real tracing unit: one
check for its two operations, no match without an operand contract, and no
match on a constant NULL address.

The [earlier check fixtures](../sched-explicit-checks/cost-summary.csv) measured
+0.3125ns/call for a NULL guard,0.625–1.875ns for valid constant-address array
selection. The [real-global word fixture](../sched-global-word-checks/cost-summary.csv)
measured+0.625ns. These are isolated check costs in KVM, not timings of these
tracing functions. The per-CPU operand rule is not given a second timing study
of the already measured NULL-branch question. An older iteration-budget
fixture costs13.4–24.5ns for16–128 iterations on another image; see
[its separate scope](../sched-explicit-checks/prior-budget-cost.csv).

## What it teaches

A compiler's access checks must also cover the address operands of lowered
instructions. The first missing fact is not necessarily the final barrier.
NULL and integer bounds checks cannot manufacture a typed native interface,
a valid heap extent, pointer lifetime or permission to write a field. Those
remain compiler or interface work, rather than runtime pointer casts.

[Short analysis and U/V/P/WK handoff](analysis.md). No verifier, JIT or budget
change. The retained image historically allows2048 subprograms rather than
upstream256; these new objects have at most36, so that limit is not exercised.
This is not pristine-upstream whole-kernel coverage.

Raw: `results/proto-sched-percpu-operand-checks-20261016-01/`. The runner reads
its two earlier raw runs in place; canonical IR/BTF/images are never copied.
With those inputs retained, run `run.py --out results/<fresh> --stage` with
`build`, `shape`, `prepare`, then `load`; run `host-controls.py --raw` before
`report.py --raw`. The source implementation is C++; Python only orchestrates
and reports.

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.

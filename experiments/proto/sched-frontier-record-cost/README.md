# Published scheduler records and per-call cost

Question: do newer published pointer contracts let the compiler inline
checked field reads, and what do seven previously untimed scheduler bodies
cost against native?

Setup: RT's complete 106-root object, real Linux globals/per-CPU storage,
normal verification with unchanged limits, direct bindings, separate KVM
native/compiled guests, identical initialized inputs and one TSC clock.
Three compiled copies/form and repeated native rounds; a final guest
alternates the compiler forms.

Result: seven guests (one failed controller start), 21 full-object admissions,
288,204 matching windows / 3,234,630 timed calls. Five bounded argument reads
inline without a checker change. Paired savings are 2.8–3.1 ns/call for
`splice_balance_callbacks` and 4.1–6.6 ns for `min_vruntime_cb_rotate`.
The latter's 8-byte spill remains. Domain-query savings are path-dependent.
All compiler forms also pass the non-sleepable entry load context.

What it teaches: published pointer bounds can remove reader calls that were
necessary after pointer erasure. Full record copies, wider trust, private
globals and higher verifier limits are unnecessary. Calls through loaded
child pointers remain a separate obligation. No real Linux entry is activated.

[Short analysis and U/V/P/RT handoff](analysis.md), [medians/tails](comparison.csv),
[paired results](paired-summary.csv), [whole 106-root census](ir.csv),
[scope](coverage.csv), [exact read sites](sites.csv).
Raw: `results/proto-sched-frontier-record-cost-20261015-01/`.

Reproduce with retained RT inputs: `run.py --out <path> --stage build`,
`image.py --out <path>`, stages `variants`, `native`, `compiled`, `clean`,
`inline`, `paired`, `context`, then `report.py` and `audit.py --out <path>`.
`build` uses RT's then-current object; reproducing these exact measurements
requires the frozen inputs identified in artifacts.csv, rather than silently
substituting a newer linked cohort. C++ performs all IR/BTF transformations;
Python orchestrates and extracts data.

The completed raw run was deleted after publication under the shared-disk
cleanup instruction. [Removal record](cleanup.md), [pushed citations](retirement.csv).

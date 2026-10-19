# Completed whole-image emitted-closure accounting

Raw: `results/wk-open-image-20261019T033119Z/object-closure/closure-completed/`. The terminal
published cohort contains 20,965 original functions:
11,229 compiled, 4,643 own-body admitted,
and 4,570 complete loads admitted. This reader
examines 4,570 actual complete loads with
named own-body admission and establishes **1,599
emitted artifact closures**. [Counts](counts.csv), [every examined root](functions.csv).

1,429 successful prior capsules match the
current actual loaded object, full P9 recipe and verifier receipt;
170 graphs are freshly audited.
The graphs contain 39 real helper instances
(per root, not unique original functions). Every emitted callee has a real
global body and named verifier success. Missing bodies remain dependency not
compiled. [Cause-only first stops](audit-stops.csv),
[blocking callee ranking](missing-body-first-stops.csv), [secondary cuts](scopes.csv).
Later stops are censored; this is not a transitive source blocking count.

This adds zero compiler calls, zero KVM boots, zero source-equivalence claims
and zero live links. The underlying compiler/image and real KVM verdicts are
recorded in the [parent census](../analysis.md); limits are unchanged.
Native boundaries, exception-entry declarations, function values and missing
global bodies keep their actual obligations. An emitted closure is not a
proof that every original source callee was independently compiled, nor a
replacement-entry verdict. Other originals remain without established closure.
All CSVs are bounded to 1 MB through the shared measurement writer.

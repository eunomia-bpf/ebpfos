# Receipt-generated function results

Question: can the current function results be reproduced without hand-written
verdicts or a second evaluation pipeline?

Setup: `tools.eval function-table` reads the function-check node IDs in
`docs/testing.md`, TEST's pytest receipts, saved JUnit and rung command/status
pairs, and MEASURE's existing per-definition summaries. The configuration is
in [config.json](config.json). It invokes no compiler, verifier or guest.
Its receipt inventory is [results.csv](results.csv); the short current view is
[docs/function-status.md](../../../docs/function-status.md).

Validation uses the existing measurement test item budget, replacing the
placement-only item with placement plus receipt-publication controls. The raw
focused test result is
[final-host-junit.xml](../../../results/measure-function-table/final-host-junit.xml).
It covers missing receipts, real saved command/status intake, first failure,
setup skips, later failed attempts, preserved draft identity, deterministic
refresh, JUnit intake and a measured zero verified share. Existing measurement
controls exercise the unchanged six-number pipeline. No new KVM execution is
claimed for this reporting change; existing KVM receipts are inputs, not a
replayed test. TEST retains ownership of actual function-check execution.
The earlier [failed test receipt](../../../results/measure-function-table/host-junit.xml)
exposed a copied undated legacy status outranking a dated failed execution.
The corrected ordering prefers execution timestamps, using filesystem time
only among undated legacy receipts; the focused regression is retained in
[receipt-order-junit.xml](../../../results/measure-function-table/receipt-order-junit.xml).

TEST's November5 scope handoff exposed a second selection bug: grouping solely
by test name let a terminated corrected replay replace the retained accepted
Native36/AOT50 A. The configuration now selects that accepted receipt, and
records maintainer cancellation as separate cohort lifecycle metadata. The
older wrapper and nested signal receipts are retained as attempts, not a new
canonical KVM failure. Exact archived rung1/2 JSON receipts are imported without
unpacking build payloads. The retained component-container check and finite
global Source JUnit have explicit scope; neither establishes complete runtime
or full-source per-view acceptance. [Cohort/scope regression](../../../results/measure-function-table/cohort-scope-junit.xml)
checks these joins, canonical selection, explicit cancellation, missing
metadata and archive-cache refresh. No KVM execution is repeated.

The maintainer's performance/table correction extends this same reader, with
no new measurement or guest run. The performance row links retained rung1
application, rung2 native/AOT and scoped use-case timing/comparison artifacts,
and identifies missing function-check metadata instead of inventing a pass.
Verified shares display fractions; receipts before the recorded NORULE
boundary `d5ace3408f` say `old rules, not comparable`. Rung4 A/B and rung5 B
use their existing acceptance/validation, owner and compressed guest-command
receipts for timestamps, actual image identities and retained-input notes.
Those receipts do not record exact tested repository or kernel commits, so
those fields remain unrecorded. Repair hashes in input notes are not tested
identities. The expanded existing focused publication test passes:
[operator-fixes-junit.xml](../../../results/measure-function-table/operator-fixes-junit.xml).

The Verification row now names the finite E-tag source-protocol property and
states that design checks are pending, so the receipt's test pass carries no
general safety claim. Its retained [raw results](../../../results/test-20261105T002641Z/default-scope-compiler/run/results.csv.gz)
record the plain program not loaded, with native and tagged programs both
returning 7. The renderer appends configured property/limit descriptions to
existing receipt scopes, preserving the test outcome and tested identities.
The same [focused publication test](../../../results/measure-function-table/verification-scope-junit.xml)
passes for this presentation change; no check is added or reconnected and
no KVM execution is repeated.

Partial receipts now qualify the displayed result as well as the scope
column. Rung5 B is a functional recheck with full rung acceptance pending;
its retained [validation receipt](../../../results/rung5-bpf/full-source/recheck-20261104T194933Z/B-validation.json)
explicitly records no Source, export or rebuild. Rung5 A still has no
independent receipt; its missing-receipt note describes the adopted rung4
inputs and disappears when an independent receipt is available. The finite
protocol, prepared-image live transaction, prepared-image per-scope control
and finite global Source results likewise name their evidence extent.
Raw outcomes, failure text and identities are preserved. Scope labels do not
add acceptance conditions or change any six-number measurement. The expanded
[focused test](../../../results/measure-function-table/partial-receipt-scope-junit.xml)
passes for scoped pass/fail labels, unchanged raw status and later independent
receipt handling. No KVM run was repeated.

The generated page now leads with committed use-case results: E4 at
`47fc477733`, E7 at `b4e3da86a8`, and the landed E1 support-native control at
`0771248159`. Each row links configuration, original report, CSVs and raw
execution evidence, and names its record commit separately from tested
checkout identity. E4 and E1 read the producers' committed paired summaries;
E7 displays median/minimum/maximum selected/original ratios from its committed
paired cells, excluding unmatched preflight/rollback observations. These are
performance statistics, not new six-number coverage measurements.

The page explicitly identifies E4 as a handwritten policy on a support-native
kernel rather than whole AOT, retains its default-stock reversal and peer
latency cost, labels E7's lack of application gain, and leaves E1's AOT arm
pending. All rows carry shared-host and scope limits. The existing
[focused test](../../../results/measure-function-table/use-case-records-junit.xml)
passes with fixed-commit reads, summary selection, paired spreads and
unmatched-observation controls. No compiler, verifier or guest was rerun.

Limits: older receipts often omit tested commits, execution dates or freshness.
Those fields remain unrecorded; current Git HEAD never fills a historical
guest identity. Archives without an available per-check receipt are not read
as hand-written acceptance summaries. Latest attempts and their raw paths do
not supersede the canonical Native49/AOT51 historical cohort. Finite function
checks do not establish full-image runtime publication. A compilation-only
measurement cannot supply a verified share. This table adds no acceptance
condition and reporting errors do not change a test's outcome.

Conclusion: TEST writes receipts and MEASURE publishes their generated view;
the implementation schedule and former agent-state table link to it. Future
whole-image six-number measurements and failure-class reporting remain with
`tools.eval measure` after NORULE reports completion.

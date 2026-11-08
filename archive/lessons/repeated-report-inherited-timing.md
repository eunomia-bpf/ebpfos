# A repeated report appended an inherited timing as another current result

A report reused the preceding run's timing paragraph and appended a new
annotation when another replay was formatted. Repeating the formatter could
therefore display two current-looking measurements without running two new
experiments. The repair had to replace the generated annotation while
preserving the actual prior measurement and every cause-table row.

## What happened

On 2026-10-10, [1eb9cb149](https://github.com/eunomia-bpf/ebpfos/commit/1eb9cb149)
published the [replay scheduling analysis and CSV](../history/wk-runs/wk-20261010T073245Z-replay-scheduling.md).
The full report inherited the preceding single-plugin clock when canonical
inputs matched. Replaying that already measured clock against the saved
page reproduced two annotations before the repair and one afterward.
Repeated formatting became idempotent; all 22 table lines and headline
counts remained unchanged. The page stayed at 40 lines / 736 words, and
26 cache/controller host tests passed. Distinct synthetic clocks occur
only in the formatting regression, not in a measured compiler run.

Raw `results/wk-20261010T073245Z/replay-scheduling/` retains rendered pages,
both formatter source versions, the prior measured record and the request.
The request queues a diagnostic change to only `loop-counts.so` after the
active baseline finishes publication and audit; the other 28 compiler
artifacts, pass order and canonical inputs stay frozen. That scheduling
step executed no compiler stage or KVM load and supplied no new elapsed
rerun time. The last completed comparison was 2,442.687395 seconds / 40.71
minutes. These scopes are recorded in the primary analysis, not newly
executed by this review.

## Root cause

The formatter treated a saved page as though it had no existing generated
timing annotation. Matching canonical inputs made the previous clock useful
historical context, but did not make appending another copy a new measured
result. This is a report-update error, separate from the earlier page-size
overflow; neither changes cached verifier evidence. [Repair and control](../history/wk-runs/wk-20261010T073245Z-replay-scheduling.md).

## Options and trade-offs

- Append each measurement. This is simple, but mixes inherited and current
  claims and grows on retries unless each annotation has a clearly separate
  historical role. It costs no Linux execution and supplies no new evidence.
- Replace the generated timing inside the existing cache paragraph. This
  needs modest formatter work and a saved-page control, preserves the
  compact cause report and actual previous raw timing, and changes neither
  compiler behavior, stock acceptance nor kernel performance. This was the
  chosen repair.
- Rebuild the entire page from underlying records. This could remove stale
  derived prose, but adds reporting work and risks losing unrelated text or
  cause rows. It was not the chosen repair and would still require keeping
  pending versus measured clocks distinct.

These are reporting options under [Design Measurement/P9](../../docs/design.md),
not runtime or verifier changes. A real changed-rule end-to-end measurement
still costs the actual compilation/load/publication work; formatter tests
cannot substitute for it.

## Decision and rule location

The existing formatter replaces its generated prior annotation before
inserting the measured one. The report's compact format lives in
[implementation Reports](../../docs/implementation.md); measured-versus-synthetic
evidence lives in [AGENTS.md Execution evidence](../../AGENTS.md).
The queued replay must publish its own analysis and extract when executed.
No raw retirement or admission gain follows from formatting.

## Notice it early

Apply the formatter twice to the actual saved populated page, including an
inherited clock. Compare the complete cause table and headline counts,
not just the number of timing strings. Keep synthetic test clocks labeled
and assert that scheduling a replay does not change the latest measured
duration. These checks address the reproduced duplication, not a new
product admission gate.

## Related lessons

- [Timing overflowed the compact report](report-timing-page-budget.md).
- [Offline cache validity](offline-cache-validity.md).
- [New stock loads versus changed objects](new-stock-loads-versus-changed-objects.md).
- [Performance attribution](performance-attribution.md).


The [October17 agent-loop extract](../../experiments/eval/agent-evolution/analysis.md) recurs with heterogeneous decision schemas:the pilot has single-window `baseline_ns/candidate_ns`,whereas paired rounds have `baseline_median_ns/candidate_median_ns`. A writer taking only the first record's fields refuses the later rows. Retain their union without relabeling single windows as medians;the corrected reader independently recomputes the paired medians and includes the resource-budget rollback separately. The first schema failure stays compressed in the cited raw run;no KVM or timing result changes.

The [U wave27 report and CSVs](../archive/experiments/u-imports/wave27-20261027/analysis.md) retain the wave25 origin of 5,991 frozen field comparisons. Copying the previous validator initially advances its expected origin to wave26; the retained report correctly stays labeled wave25 and the check refuses. Restoring the validator’s original expectation changes neither measured data nor a verifier verdict and does not rerun the old field comparisons. The initial refusal and both validator versions remain raw. This is the same inherited-versus-current reporting distinction for comparison counts rather than timings.

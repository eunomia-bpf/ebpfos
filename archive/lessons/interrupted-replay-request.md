# An interrupted replay left its request outside the pending queue

A replay request renamed to a running marker can disappear from future scheduling if an exception exits before marking completion or failure. Resuming from warm repaired artifacts also cannot supply the interrupted trial's original end-to-end timing.

## What happened

On 2026-10-10 [b88ad238](https://github.com/eunomia-bpf/ebpfos/commit/b88ad238) records frozen single-plugin replay `033216` stopping at 21,321 of 21,322 compile rows because of a damaged generated cache output. The [frozen replay code](https://github.com/eunomia-bpf/ebpfos/blob/3c5d7dbb/tools/eval/whole_image/single_pass_benchmark.py) renames the request `.json` to `.running.json` before running, but has no exception transition; `pending()` checks only the original name. The [cache-failure observation](../../results/wk-cache-faults-20261010/observation.json.gz) retains the interruption. Its 728.401 seconds measure partial compilation, not completed incremental admission.

The later [f1281288](https://github.com/eunomia-bpf/ebpfos/commit/f1281288), inspected specifically as the rule-location follow-up after this review's source boundary, retains `complete=false`, elapsed/phase data and the error, renames the request as failed, and rethrows. Its [host regression](../../tools/eval/whole_image/test_cache.py) checks a failed marker, retained error and no publication. The broader later source interval is not reviewed here. This workstream ran no replay or guest control.

The October 11 [detached watcher recovery and CSV](../history/wk-runs/wk-detached-watcher-20261011.md) records an interrupted baseline rather than a stranded replay: `020435` disappeared after assembly with no exit record, compile table or verdicts, while the sequential request remained pending. No OOM or exact signal is inferred. The next controller is launched in its own session with parent PID 1 and stdin `/dev/null`; the saved process readback establishes detachment only at that observation. The abandoned baseline supplies no completed timing, and the request freezes the actual successor only after its full audit. The original partial evidence is published before generated payload retirement. Raw: `results/wk-20261011T020435Z/controller-disappearance.json.gz` and `results/wk-cache/detached-watcher-readback-20261011.json.gz`.

## Root cause

Request lifecycle and phase completion were coupled only on the success path. An exception left neither a pending request nor a completed measurement. Repairing one producer and retaining its artifacts changes the warmth of a resumed run, so combining that recovery with the original timer would misstate the measured scope.

## Options and trade-offs

Leaving the running marker preserves a clue but strands the request. Requeueing automatically might finish work, but must retain the interrupted phase and distinguish recovered work from a fresh timing comparison. Marking failure with partial evidence and queueing a separate fresh trial costs another measurement while keeping completion and timing honest. Discarding the request or publishing partial time would lose observed failure scope. These host choices leave Linux semantics, stock rules and runtime performance unchanged and fit [Design P9/Measurement](../../docs/design.md); a completed compile repair still establishes no admission timing.

## Decision and rule location

[The replay harness](../../tools/eval/whole_image/single_pass_benchmark.py) owns request transitions and incomplete timing publication. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual executed claims and raw failure retention. The later repair adds no compiler or verifier rule.

## Notice it early

Raise an exception after renaming the request and inspect pending, running, failed and done states. Verify that failed timing is marked incomplete and canonical publication did not occur. Keep the producer recovery's elapsed time separate from the interrupted trial and any newly queued comparison.

## Related lessons

[Damaged cached output](damaged-generated-cache-output.md), [cache hashing lock](cache-global-hash-lock.md), [phase timing](queued-guest-deadlines.md), [analysis versus collected run](analysis-failure-versus-collected-run.md).

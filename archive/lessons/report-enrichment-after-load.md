# Raw compilation rows stopped reporting after the guest loads finished

A report helper can assume annotations that the normal full-run path supplies but a bounded checkpoint has not added. Failing after guest loads then loses publication of valid observations without changing what the compiler or verifier actually did.

## What happened

On 2026-10-10 [4490334c](https://github.com/eunomia-bpf/ebpfos/commit/4490334c) repaired a bounded WK checkpoint whose publisher raised `KeyError: idiom_candidates` after loading three newly compiled roots. The [original failure](../../results/wk-newly-compiled-stock-20261010/checkpoint.log.gz), [recovered summary/audit](../../results/wk-newly-compiled-stock-20261010/summary.json.gz) and [raw-row replay](../../results/wk-newly-compiled-stock-20261010/raw-row-cluster-control.json.gz) retain the sequence. Recovery reparsed the saved stock triplets and supplied actual candidate labels and the source graph without repeating KVM. Two reusable verdicts matched their parent object keys; the saturated-log verdict remained uncached.

The reporting helper now obtains missing breakdown labels from the existing census, preserves supplied annotations including empty sets, and leaves input rows unchanged. Removing labels from the retained three-root table reproduces the old input shape; the repaired helper produces the published cause/diagnostic/idiom table with no new loads. The [host regression](../../tools/eval/whole_image/test_batch.py) also distinguishes absent annotations from an explicitly empty set. This workstream did not repeat these controls.

## Root cause

The helper's input assumption matched enriched final rows rather than the actual raw checkpoint schema. Report annotation availability was treated as if it were a prerequisite already fulfilled by compilation/load completion. Candidate labels are separate from the observed terminal failure; adding them does not establish causality or an own-body verdict that was never reached.

## Options and trade-offs

Enriching every caller before reporting keeps a strict schema but adds coordination across diagnostic paths. Obtaining only missing labels in the existing helper repairs the observed raw-row input while preserving explicit annotations and input rows. Treating all missing sets as empty is cheap but loses actual candidate context. Repeating KVM would waste work and cannot repair this host schema assumption. These choices preserve Linux semantics, stock acceptance and runtime performance, and support [Design P9/Measurement](../../docs/design.md) with the original failures and saturation scope intact.

## Decision and rule location

[WK reporting](../../tools/eval/whole_image/report.py) owns missing-label handling; [Implementation](../../docs/implementation.md) owns cause-first ranking and the shared full-run path. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns retention of real load evidence. No new compiler rule or admission condition was added.

## Notice it early

Test reporting with actual raw compilation rows and a mix of absent and explicitly empty annotations. If publication fails after guest completion, recover from saved triplets first and keep report errors separate from load verdicts. Retain saturation and unreached-function limits during recovery.

## Related lessons

[Cause-first clustering](failure-cause-clustering.md), [binding report retention](cached-source-binding-reports.md), [verifier log capacity](px2-verifier-log-capacity.md), [failure attribution](first-emitted-failure-attribution.md).

The October 10 [WK second early-selection analysis/CSV](../history/wk-runs/wk-20261010T162136Z-early-gains-2.md) supplies another post-load publisher assumption: `report.cause` is called only for failures by the full reporter, but the mixed-outcome extract passed the newly admitted `build_open_how` row. Its correctly empty verifier class caused `TypeError: NoneType + str`. The repaired diagnostic extract records `admitted` explicitly and normalizes only failed/unmeasured outcomes; it leaves the real admission and closure calculation unchanged. Raw `results/wk-20261010T162136Z/early-compiled-gains-162136/` retains the first publishing source/log and all stock triplets. Saved readback reproduces fourteen records, one named success, two named rejections and eleven unmeasured bodies, without another guest. Adapting the bounded publisher to the existing helper contract repairs publication without widening the failure API or inventing a failure class for a success.

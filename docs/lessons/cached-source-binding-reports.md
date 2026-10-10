# Cached preparation omitted the source target-set reports

Reusing prepared IR is insufficient for explaining call-target barriers if the same preparation's source binding reports are absent. Consulting older reports can separate a current verdict from the target set that produced it, even when aggregate diagnostics survive.

## What happened

On 2026-10-10 [aab7fbff](https://github.com/eunomia-bpf/ebpfos/commit/aab7fbff) records WK 001808 retaining aggregate call-lowering diagnostics but not requesting static/field binding reports. SC had to consult older target-set reports for its leading hubs. Normal preparation now requests both C++ reports, saves them as cache outputs and retains compressed copies beside run evidence. The report environment settings participate in the normalized cache recipe, so an old IR-only record cannot silently satisfy the new request.

A host control seeds that older recipe, requires one recomputation, then restores byte-identical reports at a different build path without another invocation. The [eight-check CSV](../../experiments/sc-static-calls/wk-binding-report-controls-20261010.csv), [SC analysis](../../experiments/sc-static-calls/STATUS.md) and `results/sc-wk-binding-reports-20261010.tar.gz` retain the control. Preparation was mocked; no compiler or KVM execution or admission gain was measured.

WK `035509` then retained both reports, but field publication omitted the
individual 19,377 unassociated writes and the fields' unknown reasons and NULL
possibility. Aggregate counts still could not identify the writers keeping
APIC and clock open. The C++ publication report now retains the existing
analysis rows. Three existing compiler controls reproduce discovery's exact
write rows and reason counts and produce identical IR with reporting enabled
or disabled. [Analysis and CSV](../../experiments/sc-static-calls/write-sites.md)
cite `results/sc-field-write-sites-20261010.tar.gz`; no admission gain or KVM
execution is claimed.

## Root cause

The preparation cache contract described only IR output, while the review needed additional compiler output from that exact invocation. Adding output filenames alone would not change the old recipe. The [repair](https://github.com/eunomia-bpf/ebpfos/blob/aab7fbff/experiments/wk-whole-kernel/run.py) includes normalized report settings as well as the output bytes.

## Options and trade-offs

Retaining only IR is smaller but leaves source-target attribution incomplete. Reconstructing reports from an older run is convenient but does not establish the current preparation's target set. Requesting both reports in the existing C++ pass and caching them adds modest host storage and one initial recomputation while preserving reuse at different build paths. Rerunning the whole compiler or verifier solely for reports would duplicate work. These choices leave Linux behavior, stock rules and runtime performance unchanged and fit [Design P9/Measurement](../design.md). A compiler target-set report remains an obligation description rather than stock admission.

## Decision and rule location

[WK preparation](../../experiments/wk-whole-kernel/run.py) owns its output/report recipe, and [cache controls](../../experiments/wk-whole-kernel/test_cache.py) cover old-record invalidation and restored reports. [Design Measurement](../design.md) owns the link between compiler output and measured verdict; no product target authority or identity gate was added.

## Notice it early

Exercise a cache record made before a new output was requested. Compare fresh and reused reports at different build paths, and keep them beside the run's actual IR/verdict evidence. An aggregate count cannot replace the particular source stores, target candidates and refusals needed for attribution.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [cause-first clustering](failure-cause-clustering.md), [source effect census](source-census-authority.md), [static-call bindings](static-call-bindings.md).

# Cached preparation omitted the source target-set reports

Reusing prepared IR is insufficient for explaining call-target barriers if the same preparation's source binding reports are absent. Consulting older reports can separate a current verdict from the target set that produced it, even when aggregate diagnostics survive.

## What happened

The October 13 [native-caller dependency ranking/CSV](../../experiments/p-asm-files/native-caller-dependencies-20261013.md)
finds a retirement recurrence: WK `212637`'s full archive and prepared-inventory
CAS blob are absent. Preserved caller lists and 1,376 matching-run compiler
receipts recover its 179 callers' 1,663 dependencies, but cannot reconstruct
that run's complete BusyBox graph. The readback labels later `025513` path
counts separately. WK now calculates native-caller dependency ranks while
the graph is available and exports the leading twenty caller/path counts in
its committed CSV. Twenty-seven host reporting controls pass; no compiler or KVM
measurement changes. Raw: `results/p-native-dependencies-20261013/`.

On 2026-10-10 [aab7fbff](https://github.com/eunomia-bpf/ebpfos/commit/aab7fbff) records WK 001808 retaining aggregate call-lowering diagnostics but not requesting static/field binding reports. SC had to consult older target-set reports for its leading hubs. Normal preparation now requests both C++ reports, saves them as cache outputs and retains compressed copies beside run evidence. The report environment settings participate in the normalized cache recipe, so an old IR-only record cannot silently satisfy the new request.

A host control seeds that older recipe, requires one recomputation, then restores byte-identical reports at a different build path without another invocation. The [eight-check CSV](../archive/experiments/sc-static-calls/wk-binding-report-controls-20261010.csv), [SC analysis](../archive/experiments/sc-static-calls/STATUS.md) and `results/sc-wk-binding-reports-20261010.tar.gz` retain the control. Preparation was mocked; no compiler or KVM execution or admission gain was measured.

The distinct 2026-10-10 [write-site publication trap](field-binding-write-site-publication.md) occurred after WK retained both reports: aggregate counts still omitted the individual stores and reasons needed to locate open field bindings.

## Root cause

The preparation cache contract described only IR output, while the review needed additional compiler output from that exact invocation. Adding output filenames alone would not change the old recipe. The [repair](https://github.com/eunomia-bpf/ebpfos/blob/aab7fbff/tools/eval/whole_image/run.py) includes normalized report settings as well as the output bytes.

## Options and trade-offs

Retaining only IR is smaller but leaves source-target attribution incomplete. Reconstructing reports from an older run is convenient but does not establish the current preparation's target set. Requesting both reports in the existing C++ pass and caching them adds modest host storage and one initial recomputation while preserving reuse at different build paths. Rerunning the whole compiler or verifier solely for reports would duplicate work. These choices leave Linux behavior, stock rules and runtime performance unchanged and fit [Design P9/Measurement](../../docs/design.md). A compiler target-set report remains an obligation description rather than stock admission.

## Decision and rule location

[WK preparation](../../tools/eval/whole_image/run.py) owns its output/report recipe, and [cache controls](../../tools/eval/whole_image/test_cache.py) cover old-record invalidation and restored reports. [Design Measurement](../../docs/design.md) owns the link between compiler output and measured verdict; no product target authority or identity gate was added.

## Notice it early

Exercise a cache record made before a new output was requested. Compare fresh and reused reports at different build paths, and keep them beside the run's actual IR/verdict evidence. An aggregate count cannot replace the particular source stores, target candidates and refusals needed for attribution.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [cause-first clustering](failure-cause-clustering.md), [source effect census](source-census-authority.md), [static-call bindings](static-call-bindings.md).

The [October16 checked-request recurrence](../archive/experiments/sc-static-calls/WK-CHECKED-REQUESTS-20261016.md)
finds ordinary WK preparation still requesting only static/field reports,
although the compiler can emit the checked-dispatch/reference manifest. The
retained1,351-entry handoff omits the actual `pollwake` address stored by
`__pollwait`. The same preparation/cache path now saves that third output; a
prior two-report record recomputes, and fresh/reused compressed bytes match.
Ten Python controls pass. The existing LLVM planner checks all98 historical
scheduler blockers plus that observed source address, repeatably preserving
the99 bodies and global initializers. Requests grant no binding, callback ABI,
native layout compatibility or admission. Compressed diagnostics remain under
`results/sc-wk-request-capture-20261016/` until publication/retirement.

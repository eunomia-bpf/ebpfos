# A task lifetime was treated as an application request boundary

Pinning a pathname generation to a Linux task does not identify where an application request starts and ends. An atomic generation update or a fixed lease can therefore leave one request reading different generations, or keep later requests on an obsolete generation.

## What happened

The [July 8 explanation and July 10 correction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/20-通俗解释-FaaS与三重点与BranchFS与agent定位.md), certificate-rotation section, withdrew an arbitrary black-box zero-mismatch promise after a fixed-time lease calculation. It then asserted that PHP-FPM, prefork and synchronous workers supplied one process per request, without retaining evidence that task lifetime ended at each request. The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), scene 3, kept the restricted request claim and excluded event-loop workers. The review’s mismatch rate is a calculation, not a retained executed count. Inference: if any such worker serves subsequent requests, per-task pinning still needs an observed application boundary; serving one request at a time is insufficient. No request-boundary experiment or general zero-mismatch proof is supplied by these documents.

## Root cause

The proposed kernel selector observed a task and generation, while the claimed consistency interval was a higher-level request. Neither a timer nor a process label supplies that missing interval.

## Options and trade-offs

Atomic rename or a map-word change gives a publication point but cannot alone establish consistency across separate reads. A real retained directory/object reference can bind a known read session; explicit application begin/end can bind a request, at integration effort. One disposable task per request can make lifetimes coincide at process/setup cost. A timeout trades freshness against coverage and leaves unbounded request lengths unresolved. Keeping a task pinned forever trades consistency against future updates. These are available designs inferred from the stated contract, not measured comparisons. Today compiled whole-call epochs preserve actual calls under P5; they do not create arbitrary userspace request boundaries, and stock verification supplies no request-level theorem.

## Decision and rule location

The universal black-box promise was withdrawn, but the restricted worker/request premise remains unverified in the retained record. [Design Safety/P5 and P4](../../docs/design.md) owns stated call lifetimes and Linux equivalence; [AGENTS.md Execution evidence](../../AGENTS.md) forbids promoting a bounded observation to a proof. General automatic application-request binding remains **open** as a historical proposal, outside the current compiler requirement.

## Notice it early

Run two requests on the same worker, switch between their reads, and observe task identity and the retained generation. Separately test a request longer than a lease and an update between two opens; distinguish publication atomicity from read-session consistency.


The October19 [in-flight service case](../../experiments/rt-live/groups-inflight-20261019-01-analysis.md)
keeps two long-lived workers on their inherited versions while their parents
select, refuse and roll back other views. All24 final liveness checks fall
inside request-loop intervals;16,992 compiled calls match each worker's binding
at birth. The generic reader must retain that birth binding, rather than
relabel old calls with the parent's current selection. This demonstrates
generational ownership on one immutable shared group_info. It does not remotely
update an existing worker, make task lifetime equal request lifetime, or supply
black-box request-boundary detection.

The [October21 surviving-worker exec comparison/CSV](../../experiments/rt-live/surviving-exec-views-20261021/analysis.md) finds a concrete read-session boundary inside task lifetime. The first new image could publish shared values before the other new image finished reading the previous values; both native and compiled guests retain failed checks. The existing pre-exec barrier covered the older readers, not the new images. A second barrier waits for both new images to finish those reads before either writes the next phase. Raw failures and corrected runs remain in `results/rt-surviving-exec-views-20261021-01/`. This repairs an explicit fixture protocol; it does not infer application request boundaries or prove arbitrary update consistency.

# The service runner depended on a disabled proc interface

A workload runner can time out before its advertised readiness probe when an earlier process-observation step requires a kernel configuration option that the guest lacks.

## What happened

The July 28 [V2 attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-3.md) and [result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-result-review.md) record another failed service-start wait after moving served files to guest-local storage. The source first read /proc/<master>/task/<master>/children; CONFIG_PROC_CHILDREN was disabled in the tested kernel. The short-circuit prevented the HTTP check after a failed worker read. Raw: results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-v2-preflight-v3/. The review identifies this as the strongest source-backed explanation, not a logged proc errno. Zero published successful poll attempts alone does not prove zero HTTP requests.

On October 1 [the whole E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) retained an older guest at `results/e3-20261001T074022Z/`, failing before the oracle because procfs was absent and futex unavailable. An unthreaded retry at `...T074221Z/` reached checkpoint one but still lacked procfs, so it remained explicitly outside E3 results. The [24489ee0 configuration fragment](https://github.com/eunomia-bpf/ebpfos/blob/24489ee0/experiments/e3-replace/kernel.config) lists PROC_FS, FUTEX, KCMP, DEVTMPFS/MOUNT, BPF_SYSCALL and DEBUG_INFO_BTF. The direct configured substrate image passed the 30,000-record native baseline at `...T075311Z/`; no cutover ran.

## Root cause

The runner had an undeclared dependency on an optional proc interface. Earlier permission explanations did not establish the root cause of this later timeout; the missing-interface attribution is an inference from configuration and control flow.

For this earlier E3 failure, the source record reports unavailable guest interfaces directly; unlike July's narrower PROC_CHILDREN attribution, this is not an inferred timeout explanation. Removing the threaded fixture isolated futex dependence but did not create the procfs interface required for the remaining identity checks. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md).

## Options and trade-offs

Enabling the actual proc feature preserves the intended worker-observation method with a kernel rebuild; it is a diagnostic configuration choice, not a new substrate operation. A different process-observation method avoids that dependency but must still identify real workers and reloads. Longer waits cannot create a disabled interface. Neither remedy proves stock admission, completed service rotation or a performance benefit; today’s compiled kernel must implement whichever Linux interface its workload actually uses.

Using the intended guest configuration costs an image build but preserves the real process/FD oracle. Removing a thread simplifies diagnosis; deleting process observations would weaken the experiment rather than implement the missing interface. Longer timeouts cannot supply procfs or futex. A configured native baseline changes the measured image and remains a control, not stock admission of unmodified source, live replacement or a speed result. Today's compiled kernel must provide the Linux interfaces selected for its workload. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md), [design](../../docs/design.md).

## Decision and rule location

The V2 protocol closed without a successful formal result. The precise runtime error remained unlogged. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require the actual workload boundary and honest failure scope.

## Notice it early

Probe each required proc file in the guest before launching the service, and preserve the first failing operation and errno rather than only the final readiness timeout.

Check the guest's actual procfs mount and configured process, futex and descriptor-comparison interfaces at their first use. Keep pre-oracle failures separate from stream and cutover outcomes. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md).

The [October19 live worker delegation](../../experiments/rt-live/live-delegation-20261019-01-analysis.md) retains an initial native exit4 before workers and compiled readiness refusal. The new transport used AF_UNIX while the inherited native configuration had CONFIG_NET disabled. This attribution is inferred from configuration,exit point and the corrected same-image pipe run;the raw socket errno was not recorded. Reusing existing private pipes/pidfd_getfd plus an independently pinned outgoing descriptor avoids changing the image. Six final KVM boots execute real post-launch transfers and application comparisons;the two socket boots earn no execution/benefit credit. Keep setup dependencies distinct from verifier or compatibility failures,and retain the first transport/source form.

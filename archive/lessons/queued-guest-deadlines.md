# A guest deadline expired while the guest was still queued

A timeout intended to bound a running VM also covered waiting for a shared KVM lock. A queued experiment could be killed before receiving its execution budget, and its QEMU child could remain running.

## What happened

On 2026-10-06 [ffac268e](https://github.com/eunomia-bpf/ebpfos/commit/ffac268e) moved the guest deadline into the runner, after lock acquisition, and removed the parent's redundant load-command deadline. Nineteen host diagnostics included a real lock wait longer than the configured guest deadline. The [complete contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/ffac268e/runtime/NATIVE-COHORT.md#guest-deadline-control-2026-10-06) records two four-vCPU KVM controls using the same 755 objects and matching image: 23 admissions, 21 clean exercised roots, 6,270 compiled calls, identical BusyBox output and no verdict movement. Raw: `results/r-guest-deadline-20261006.tar.gz`. The call-total change was explicitly excluded from compiler gain.

## Root cause

Queue waiting and VM execution shared an outer deadline, while process cleanup belonged to the inner runner. The timeout therefore measured the wrong interval and could interrupt the process that owned cleanup.

## Options and trade-offs

Increasing the outer timeout merely moves the failure and makes genuine hangs slower to notice. Starting the execution deadline when the VM starts preserves the requested runtime budget and keeps child cleanup with its owner. A queue can have a separately reported wait limit when resources require one; timeout must then mean queued, not verifier rejection. Removing an unnecessary global queue avoids contention, but concurrent runs still need distinct outputs and adequate resources. None of these choices changes Linux semantics, stock admission, or compiled runtime performance; the cost is orchestration work. Today's [implementation plan](../../docs/implementation.md) requires actual KVM evidence, not a particular historical lock policy.

## Decision and rule location

The recorded runner repair changed deadline placement only. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful execution evidence and shared-resource discipline. The native composition mechanism is retired by [design.md](../../docs/design.md); this lesson applies to current guest orchestration without restoring that mechanism.

## Notice it early

Record queue acquisition and guest start separately. Test contention lasting longer than the guest budget, and check that termination reaps QEMU. Classify queue expiry, VM timeout and a completed verifier rejection separately.

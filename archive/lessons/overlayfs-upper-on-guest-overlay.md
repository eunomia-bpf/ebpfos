# The guest overlay could not serve as an OverlayFS upper

A writable guest path is not necessarily a supported upper filesystem for another OverlayFS mount. Setup can fail before a filesystem comparison begins.

## What happened

The [June 15 external-baseline report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-external-baselines-implementation.md) records the KVM attempt RUN_ID=20260615T-kvm-overlayfs-diagnose failing with filesystem on the /tmp upper not supported as upperdir. Virtme’s writable /tmp overlay was unsuitable. Moving scratch to an explicitly mounted guest tmpfs at /run/namei-ext-baselines made the single OverlayFS control pass with RUN_ID=20260615T-kvm-overlayfs-tmpfs; the later four-baseline smoke also passed. The record names these run IDs but does not give their full raw-result directories. This fixed mount capability, not source-matched disk-backed performance.

## Root cause

The proposed upper directory inherited the VM’s overlay filesystem rather than the required supported backing. The report directly identifies the failing mount substrate.

## Options and trade-offs

A dedicated supported scratch mount resolves setup at modest effort; tmpfs is useful for this bounded smoke but changes storage cost. A source-matched disk-backed mount costs preparation and space when disk performance is the claim. Dropping OverlayFS or treating mount failure as pass would conceal the missing control. Today’s separate native oracle must match the workload; these native mount diagnostics imply no stock admission of the compiled OS. See [storage backing](benchmark-storage-backing.md) before interpreting timings.

## Decision and rule location

The historical smoke used guest tmpfs and retained diagnostic scope. [Design P4/Measurement](../../docs/design.md) owns comparable native conditions; [AGENTS.md Execution evidence](../../AGENTS.md) owns actual failures.

## Notice it early

Inspect the upper/work directory’s actual filesystem before mounting. Preserve the kernel mount diagnostic, and distinguish supported setup from an appropriate storage substrate for the intended timing claim.

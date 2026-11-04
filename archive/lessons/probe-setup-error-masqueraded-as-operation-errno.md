# A probe setup error could satisfy the expected syscall errno

A missing-path probe is invalid if it fails before performing the pathname operation. Using one errno field for credentials, cgroup movement and the syscall can make setup ENOENT look like the required absence.

## What happened

The August 7 [Spindle entry-absence oracle](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-07-spindle-rq2-entry-absence-oracle.md) records a follow-up review finding setup and operation errors encoded in one integer. The probe moved cgroup and dropped uid/gid before fstatat; an early setup ENOENT could be accepted as pathname absence. The repair transported setup status separately and required successful setup plus observed syscall ENOENT. Host builds and twelve analyzer checks admitted a later fresh preflight; no executed false-success probe is claimed by that review.

The [complete scoped child-probe repair](https://github.com/eunomia-bpf/ebpfos/commit/2812ef3e) separates `setup_error` and `operation_errno` in the pipe message. The parent requires complete transport and successful child exit, rejects setup failure, and only then exposes the syscall errno. Its published withdrawal row carries observed/expected operation errno and pass, rather than the complete setup message; the interface discriminates setup from absence without preserving every setup cause in that row. The [entry-absence report](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-07-spindle-rq2-entry-absence-oracle.md) records the review repairs, not an executed setup-error injection. The later [formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) reports 20 fresh non-root fstatat probes observing ENOENT and exact loader failures at `results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/`. That supplies bounded real operation observations after the repair; it does not establish every transport/setup failure path.

A distinct load-stage version of the same attribution problem appears in [53bcae4d](https://github.com/eunomia-bpf/ebpfos/commit/53bcae4d), September 19. The [whole pointer/lifetime README](https://github.com/eunomia-bpf/ebpfos/blob/8e7132f5564cd0b8fc409c002aa3fdecdeb95a3f/tests/pointer-lifetime-invariant/README.md) correctly marked the program-type half of its invariant-flag gate test inconclusive: the identical TRACEPOINT control without that flag rejected too because the measured kernel did not support the type. Supported syscall-program controls did discriminate exact flag combinations, with EINVAL and empty verifier logs at the syscall gate. Raw: `results/pointer-lifetime-authority-kvm-20260919-v2/` and `results/pointer-lifetime-callback-kvm-20260919/`. The [October 1 K delta](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md) records removal of the custom invariant analyses; these are inherited diagnostics, not current stock-admission tests. No executed false-pass control is claimed: the historical report retained the limitation.

## Root cause

The raw interface collapsed operations from different stages into the same result domain. Matching the expected number could not identify which operation produced it.

Unsupported program-type preparation and the proposed flag restriction both produced rejection before the intended semantic comparison. Inference: without a supported same-type unflagged baseline, the negative could not isolate which condition rejected. This is the same stage-attribution problem as a pathname probe matching setup ENOENT. [Explicit inconclusive control](https://github.com/eunomia-bpf/ebpfos/commit/53bcae4d).

## Options and trade-offs

Separate stage status and operation return/errno, with modest reporting and transport effort. The cited child protocol retains a simple overall failure return while separating the values needed by the absence predicate; preserving detailed setup causes in published output would require additional reporting, without adding product-path work. No timing gain was isolated. A single aggregate error is useful for overall failure but insufficient for a negative semantic oracle. Probing as root avoids credential setup while changing the permission subject. Accepting setup failures weakens evidence; stock verifier admission does not prove a user-level syscall was attempted and no performance benefit follows from clearer errors.

Reporting the unsupported pair as inconclusive preserves the actual observed failure with no new runtime cost. Using an image that supports that program type can test the type restriction but changes the experiment subject and needs separately identified evidence. Treating any rejection as a passing authority check would hide the missing control. Useful operation-specific negatives require a working baseline and the actual failure stage; they neither justify a custom verifier mode today nor establish Linux fidelity or performance. [Whole historical battery](https://github.com/eunomia-bpf/ebpfos/blob/8e7132f5564cd0b8fc409c002aa3fdecdeb95a3f/tests/pointer-lifetime-invariant/README.md).

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest observed operations; [design Verification and Measurement](../../docs/design.md) separates safety, Linux behavior and performance. The historical child protocol separated setup from operation. [Child failure attribution](historical-evaluation-harnesses.md) records the related loss of diagnostic stage.

The battery reported this subclaim as inconclusive while retaining supported flag controls. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) now excludes custom analyses and requires bounded honest outcomes; [Design Verification](../../docs/design.md) keeps stock context rules unchanged. The historical unsupported-type case supplies no proof of the intended gate. [Historical decision](https://github.com/eunomia-bpf/ebpfos/commit/53bcae4d).

## Notice it early

Inject the expected errno at every pre-operation setup stage. Require those cases to fail the probe and retain evidence that the intended syscall actually executed.

Run an otherwise identical supported control without the property being tested. If it also fails, locate the earlier failure and withhold the proposed semantic attribution. Preserve an empty verifier log as evidence of a pre-verifier gate, not an instruction-safety verdict. [Retained control pair](https://github.com/eunomia-bpf/ebpfos/commit/53bcae4d).

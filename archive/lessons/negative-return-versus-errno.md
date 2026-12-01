# A chained helper failure lost its negative error code

A helper returning a negative error code need not set errno. Combining it with another operation in a Boolean expression and returning minus errno can lose the actual failure.

## What happened

The [June 15 baseline review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-external-baselines-review-revision.md) found setup paths using chained set_path or mkdir operations followed by return -errno. A set_path failure could lose -ENAMETOOLONG. The repair saved each return value and returned it directly; cleanup also preserved rm_rf’s negative error. The corrected KVM baseline smoke was `results/eval-osdi/baselines/20260615T-kvm-external-baselines-content-v1/`. The report identifies the code defect but does not supply a separate executed overlong-path negative run.

## Root cause

The chained expression mixed two error conventions and discarded the helper’s return value. The review directly establishes the defect; a particular false-zero execution is not reconstructed here.

## Options and trade-offs

Preserving each operation’s declared error result costs little and retains Linux-style error meaning. Standardizing an owned helper API can reduce future ambiguity but requires auditing callers. Relying on ambient errno is terse and incorrect for helpers that do not set it; accepting zero or a generic error loses diagnosis. Faithful compiled Linux must retain source error/control behavior within stock-admitted code. This runner repair supplies no product admission or performance result.

## Decision and rule location

The historical runner returned saved helper errors. [Design P4/Compilation](../../docs/design.md) owns source semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns raw failure reporting.

## Notice it early

Read the callee’s error convention at each chained call. Exercise the first operation’s failure independently of later syscalls and inspect the returned value rather than only the final errno.

The [October20 RT VMA query batch/CSV](../experiments/rt-live/vma-batches-20261020/analysis.md) caught another convention mismatch in its native oracle: `bpf_map_update_elem` returned −EFAULT (−14) and set errno to EFAULT (14), while the fixture required the raw-syscall return −1. The native test stopped before publication. Checking libbpf’s negative error result gives 240 matching pinning/permission cases after the fix; the original failure and exact returned values remain in the raw output.

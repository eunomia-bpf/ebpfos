# A callback signature changed without its implementers

Changing a kernel callback type requires changing every implementation, stored function pointer and forwarding caller. Updating only the immediate user can leave configuration-dependent subsystems uncompilable.

## What happened

On 2026-10-05 kernel [b7ff9a974](https://github.com/eunomia-bpf/ebpfos-linux/commit/b7ff9a974) repaired the preceding `953b1ab38` signature change to `btf_struct_access`. Adding a first `const struct bpf_prog *` argument had updated only verifier.c and sched/ext.c. The kernel commit records incompatible-pointer-type errors in io_uring and networking and updates eight files, including HID, qdisc, TCP congestion control and the netfilter callback pointer plus its forwarding callers. Implementations not needing `prog` mark it unused; forwarding paths pass the real argument. Parent [ea9c25dc](https://github.com/eunomia-bpf/ebpfos/commit/ea9c25dc) repinned the repair and reported a clean coherent build. [6d45b916](https://github.com/eunomia-bpf/ebpfos/commit/6d45b916) separately records nine package KVM differentials with equal outputs on that build, raw package results located below. These are historical native-route controls, not end-state admission or a rerun by this workstream.

The package manifest in [6d45b916](https://github.com/eunomia-bpf/ebpfos/commit/6d45b916) locates those nine guest results under `results/omp-package-differentials-b7ff9a9-20261005/`, one directory per package and seed.

The [compiler callback follow-up/CSV](../experiments/p-asm-files/source-callable-20261020/analysis.md) reproduces the same interface drift after per-function extraction removes other functions' address users. Preparation now retains that source-use fact for fixed register interfaces; private argument lowering preserves those prototypes instead of introducing incompatible scalar packets. Retention-only and metadata-only witnesses, declarations, variadic interfaces and wider argument lists keep their existing rules. Matched relinking advances 35 first refusals while preserving all eight admissions and seven complete closures in the affected batch.

## Root cause

The declaration's changed calling interface was not propagated through the whole callback graph. Partial source updates affected optional configurations beyond the initial consumer.

## Options and trade-offs

Casting incompatible callbacks or suppressing diagnostics hides a real calling mismatch. Updating all implementations and forwarding declarations costs a cross-tree search and representative builds, preserving existing behavior where the argument is unused. Removing an unnecessary API change avoids maintenance entirely; any retained L1 addition must justify a real safety property and upstream fit. Today's design limits kernel changes to policy-free L1 and keeps stock verifier semantics; this historical repair is no authorization for a custom verifier callback. It established build coherence, not runtime speed or complete Linux compilation.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) limits kernel changes and pins the submodule; [design.md](../../docs/design.md) owns the L1 boundary. Fix complete interfaces before measuring the resulting image, and do not credit a host build as kernel execution.

## Notice it early

Search callback declarations, assignments and indirect forwarding paths together, including optional subsystems. Treat incompatible-pointer errors as interface failures. Compare the actual built image and modules before interpreting guest results.

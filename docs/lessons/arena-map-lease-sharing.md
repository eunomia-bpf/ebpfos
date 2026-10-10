# An exclusive component lease prevented shared arena methods

Two programs can share an ordinary BPF arena while a project-added component lease prevents the same pair from loading. That failure measures the lease policy, rather than a stock verifier inability to share memory.

## What happened

On 2026-10-01, the [complete arena sharing record](../history/toolchain-before-end-state/arena-compat-probes/arena-cross-program.md) reports an ordinary writer/reader pair sharing values 11 and 13. With component flags, the second load returned `EBUSY`; a single-program dispatcher worked. The result repeated on a newer image. Closing the writer FD still gave an immediate `EBUSY`, while a one-second-later retry succeeded with the state retained. A userspace mapping also excluded component loading in both tested directions. Evidence: [af7ff746](https://github.com/eunomia-bpf/ebpfos/commit/af7ff746), `results/arena-cross-program-{mux,current,handoff-extracted,mmap}-20261001/`.

On October 6 the [component PUSHF regression](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/p-planner/PUSHF-COMPONENT.md), committed in [4ed6d66d](https://github.com/eunomia-bpf/ebpfos/commit/4ed6d66d), initially reused an exclusively owned map and failed the fixture for that reason. A mapless fixture isolated the intended kfunc registration comparison: three marked component shapes changed from reject to admit, while restricted shapes remained rejected. Raw attempts and completed guests are retained in `results/p-pushf-component-20261006.tar.gz`. These were admission/emission observations, not execution: the selected configuration lacked test-run. Giving the diagnostic unnecessary shared storage mixed lease policy with opcode availability; removing that storage costs little and isolates the real question without weakening stock semantics. A mapless fixture cannot establish actual shared-state safety or BusyBox gain. Detect this by comparing map ownership/FD lifetimes before treating a second load failure as an instruction-contract failure.

## Root cause

The record attributes the second-load refusal to L1's exclusive map lease. Inference: treating map ownership as program ownership conflated a state object's lifetime with the lifetime of one method. FD closure was not immediate retirement of the program's lease.

## Options and trade-offs

A dispatcher avoids the lease conflict with little work, but combines verification and loading and says nothing about a full Linux object's behavior. A package-wide lease could allow multiple methods while excluding userspace mappings, at the cost of a coherent package lifetime and retirement protocol. Neither option turns arena confinement into typed memory safety. Today's in-place BTF memory and compiled component calls avoid that compatibility architecture and copying, but still require object lifetime and switching analysis; no performance advantage was measured here. See [the design](../design.md).

## Decision and rule location

[Design, Not part of the design](../design.md) retires arena compatibility tiers. The observed sharing restriction is a historical L1 policy fact, not an open requirement to restore the lease. General state/code lifetime remains part of Design Safety.

## Notice it early

Compare ordinary and component-flag loads on the same image, and distinguish FD closure, map retention and actual retirement. A successful one-program test cannot establish multi-program publication.

## Related lessons

[Arena confinement](arena-confinement.md), [function and type safety units](function-type-safety-units.md), [RCU publication and retirement](px1-rcu-publication-retirement.md).

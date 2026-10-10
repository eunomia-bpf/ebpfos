# Runtime fallback did not supply static admission

A runtime branch that validates arguments and otherwise calls native Linux does not prove that the translated source is statically safe for the intended complete caller protocol.

## What happened

The [checked bounded root](../history/runtime-before-end-state/checked-bounded-root-main.md), [checked output root](../history/runtime-before-end-state/checked-output-root-main.md) and [BusyBox checked-entry default](../history/runtime-before-end-state/busybox-checked-entry-default.md) preserve the checked-entry experiments. The [native cohort archive](../history/runtime-before-end-state/NATIVE-COHORT.md) reports fallback and observed provider counts separately. On 2026-10-06 [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) excluded runtime-checked fallback; [the removal record](../history/2026-10-06-transitional-removal.md) inventories its deletion.

The October 1 [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md), after [6521a243 added the oracle](https://github.com/eunomia-bpf/ebpfos/commit/6521a243), separates a native eventfd smoke from compiled behavior. In four-vCPU KVM, `results/w-blocking-20261001/eventfd-linux-oracle-final/guest.log` recorded zero milliseconds of reader CPU in each 250-ms wait window, read value seven, EINTR on SIGUSR1 and three Linux entries. The no-provider component-mode negative control at `.../eventfd-no-provider-final/guest.log` also counted three native fallback entries and correctly failed. Z's provider still stopped at libbpf before verification. The pending component oracle required an actually published handle/role; neither successful native sleeping nor the route-mode label proved compiled wait/signal execution.

## Root cause

Inference: runtime checks made one tested input path usable while leaving the static proof and native implementation dependency intact. Zero observed fallback only describes that workload window.

Inference from [the native and negative controls](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md): output and blocking behavior can look correct because the existing Linux implementation still performs them. Counting the actual execution path prevents treating compatibility as completed translation.

## Options and trade-offs

Fallback protects compatibility for a mixed-runtime prototype but adds checks, double implementations and unpredictable overhead. Specializing a genuinely fixed source assumption can be valid if recorded and retired when it changes, but cannot invent stronger pointer authority. Static idiom lowerings and compiled caller protocols take more effort; they fit P1/P3/P4 and give the stock verifier the actual program to check.

The native smoke cheaply validated the harness's wait, wake and signal observations. The no-provider negative control added evidence that fallback could not pass the compiled-mode test. A real source-provider differential required migration, queue/lock mapping, publication and stock acceptance at much greater effort; [W reported that path as pending](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md). Busy polling would alter scheduling/CPU behavior even if values matched. The recorded zero-ms native sample is bounded and rounded, with no compiled CPU-cost or speed claim. Today [Design Compilation and Not part of the design](../design.md) requires complete compiled operations without native fallback.

## Decision and rule location

[Design P3 and Not part of the design](../design.md) exclude runtime checks as an admission path and native fallback. Source-required guards remain part of faithful compilation.

## Notice it early

Look for a runtime escape to native code or a test argument standing in for an unknown caller. Report zero fallback as a scoped observation, never a complete closure proof.

Run the same oracle with no provider and require the compiled-path check to fail. Observe actual path counters alongside blocked task behavior, CPU time, values and signal result. Name native smoke and compiled execution separately in the report. [Whole W oracle record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Related lessons

[native imports](native-imports.md), [source less admissions](source-less-admissions.md), [typed memory model](typed-memory-model.md).

# Runtime fallback did not supply static admission

A runtime branch that validates arguments and otherwise calls native Linux does not prove that the translated source is statically safe for the intended complete caller protocol.

## What happened

The [checked bounded root](../history/runtime-before-end-state/checked-bounded-root-main.md), [checked output root](../history/runtime-before-end-state/checked-output-root-main.md) and [BusyBox checked-entry default](../history/runtime-before-end-state/busybox-checked-entry-default.md) preserve the checked-entry experiments. The [native cohort archive](../history/runtime-before-end-state/NATIVE-COHORT.md) reports fallback and observed provider counts separately. On 2026-10-06 [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) excluded runtime-checked fallback; [the removal record](../history/2026-10-06-transitional-removal.md) inventories its deletion.

## Root cause

Inference: runtime checks made one tested input path usable while leaving the static proof and native implementation dependency intact. Zero observed fallback only describes that workload window.

## Options and trade-offs

Fallback protects compatibility for a mixed-runtime prototype but adds checks, double implementations and unpredictable overhead. Specializing a genuinely fixed source assumption can be valid if recorded and retired when it changes, but cannot invent stronger pointer authority. Static idiom lowerings and compiled caller protocols take more effort; they fit P1/P3/P4 and give the stock verifier the actual program to check.

## Decision and rule location

[Design P3 and Not part of the design](../design.md) exclude runtime checks as an admission path and native fallback. Source-required guards remain part of faithful compilation.

## Notice it early

Look for a runtime escape to native code or a test argument standing in for an unknown caller. Report zero fallback as a scoped observation, never a complete closure proof.

## Related lessons

[native imports](native-imports.md), [source less admissions](source-less-admissions.md), [typed memory model](typed-memory-model.md).

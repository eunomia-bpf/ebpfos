# Absent file-operation bindings changed poll readiness and skipped release

A missing provider must be distinguished before entry for every object operation, including poll and release. Handling only read/write/seek leaves lifecycle and readiness behavior wrong even when ordinary I/O fallback works.

## What happened

On 2026-10-02, clean KVM kernel 0c56cb5d2 returned eventfd poll mask eight instead of native four and traced zero eventfd_release calls after close without a binding. Kernel f368cbacc repaired missing-before-entry handling: the clean four-vCPU guest returned mask four, entered the native route once and called release once. A rebuilt unchanged-source mem.c package also passed its scoped takeover tests. Raw: results/m3-fops-absent-20261002/{baseline-3,fixed-clean,eventfd-native-clean,char-source-clean}/. The older numeric-effect-ID failure remained a separate failed package. [Whole missing-binding lifecycle report](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md), kernel commits `0c56cb5d2` and `f368cbacc` cited there.

## Root cause

The source record identifies omitted poll/release handling in the generic file route. Inference: normal I/O method coverage was mistaken for the complete object protocol. [Whole missing-binding lifecycle report](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md), kernel commits `0c56cb5d2` and `f368cbacc` cited there.

## Options and trade-offs

The historical pre-entry native retry preserved readiness and release at small generic route effort; retry after entry could repeat source effects and was prohibited. Returning a generic error avoids replay but changes native semantics and can leak state if release is omitted. Today's native coexistence/fallback is retired: complete compiled operations and retirement must preserve the same lifecycle under stock checks. No performance gain follows from the correctness repair. [Whole missing-binding lifecycle report](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md), kernel commits `0c56cb5d2` and `f368cbacc` cited there.

## Decision and rule location

Missing-before-entry handling covered poll and release in the retired route. [Design Components, data and versions and Safety](../../docs/design.md) and [live-object ownership](live-object-ownership.md) own complete lifecycle; [native fallback](native-fallback.md) records retirement. Complete compiled file lifecycle remains **open**. [Whole missing-binding lifecycle report](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md), kernel commits `0c56cb5d2` and `f368cbacc` cited there.

## Notice it early

Test an absent binding separately for every callback, including readiness and final close. Observe actual release and state retirement, and distinguish missing-before-entry from a fault after source work starts. [Whole missing-binding lifecycle report](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md), kernel commits `0c56cb5d2` and `f368cbacc` cited there.

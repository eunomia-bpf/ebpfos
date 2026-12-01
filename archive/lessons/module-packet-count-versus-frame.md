# Module-wide packet counts did not describe one function's stack

Counting temporary argument packets across a module cannot predict how much reusable storage exists in one emitted function. The relevant frame contains that function's live allocations after inlining and optimization, including source storage unrelated to those packets.

## What happened

On 2026-10-10 [98c9234e](https://github.com/eunomia-bpf/ebpfos/commit/98c9234e) retained a negative replay of `bpf_is_state_visited` using WK's frozen `001808Z` recipe. Fifteen packet sites spanned nine functions. Both the old and corrected packet plugins still failed the root's stack limit; no object was emitted or loaded. Evidence: `results/u-packet-state-replay-20261010.tar.gz`, retained `summary.json`, and the [frozen U table](https://github.com/eunomia-bpf/ebpfos/blob/98c9234e/archive/experiments/u-imports/STATUS.md).

Earlier same-recipe checks restored `show_stat` and `event_trace_init_fields`, but `perf_event_ksymbol` still had overlapping source allocations. Those outcomes remain in [the call-lifetime lesson](scalar-argument-packet-lifetimes.md). The state-verifier replay ended this packet follow-up without an admission or execution gain.

## Root cause

The module statistic combines different functions' storage sites and omits the actual root's allocation lifetimes and backend frame. Inferring reusable bytes from it alone confuses analysis scope with physical storage. The retained negative establishes that this repair did not clear the root; it does not identify every remaining allocation's contribution.

## Options and trade-offs

Module counts are cheap for finding candidates, but weak for estimating a stock frame-limit gain. Inspecting the selected function after inlining, including maximum offsets and live source objects, costs targeted compiler work and addresses the actual limit. Shortening proven compiler-owned lifetimes preserves Linux semantics with no intended runtime cost; shortening overlapping or escaping source lifetimes would not. Moving live state to shared/per-CPU storage adds aliasing and re-entry obligations. [Design P2/P3/P4/P9](../../docs/design.md) requires a generic faithful repair and unchanged stock limits; emission and measured admission remain separate.

## Decision and rule location

[Implementation workstream rules](../history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster) require expected gain from WK rows and honest negative results. The [scalar-packet pass](../../tools/componentizer/idioms/scalar_arg_packets.cpp) owns eligible call lifetimes; this failed replay adds no new product rule or stack-budget exception.

## Notice it early

Partition temporary counts by actual function and inspect its post-inlining frame before predicting a gain. Retain a before/after replay of the named root even when related functions improved, and label codegen failures as having no load verdict.

## Related lessons

[Call-packet lifetimes](scalar-argument-packet-lifetimes.md), [stack boundary diagnostics](px2-stack-diagnostic-boundary.md), [call-live spills](px2-call-live-value-spills.md), [zero-gain probes](zero-gain-probes.md).

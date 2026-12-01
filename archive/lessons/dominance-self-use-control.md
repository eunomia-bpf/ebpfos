# A declaration placed at its own checked use hid the real bug

A compiler control can appear safely refused for an unrelated reason when its metadata declares a value at the very instruction being checked. The control then fails to exercise the missing analysis it was intended to expose.

## What happened

The initial SC integer-address control on 2026-10-10 placed the retained native declaration at its checked store. LLVM's value-dominance API made that definition unavailable inside itself, so the analysis refused before exposing the missing code-storage mark. Moving the declaration before the use reproduced the actual data-only/empty-domain omission. [b8ea8c0a](https://github.com/eunomia-bpf/ebpfos/commit/b8ea8c0a) changed the fixture placement; the product dominance test stayed unchanged. Evidence: `results/sc-integer-address-erasure-20261010.tar.gz`, including `dominators-excerpt.txt`, baseline/final controls and frozen sources; [source-effect record](callable-storage-derived-pointers.md). This is host C++ compiler evidence, not KVM execution.

## Root cause

The test's declaration-availability condition failed before its intended storage-effect condition. LLVM value availability within an instruction differs from a casual claim that a control-flow node dominates itself.

## Options and trade-offs

Weakening the product dominance test might make the control reach its target but could admit unavailable declarations and would change the wrong contract. Placing a real earlier declaration costs little fixture work and isolates the observed omission. Separately testing before-use, at-use and non-dominating declarations requires more coverage but distinguishes the two conditions. The correction has no measured runtime cost, does not alter Linux semantics or stock admission, and supports the generic compiler analysis required by [Design P2/P4](../../docs/design.md).

## Decision and rule location

The fixture supplies its declaration before the checked use; product dominance semantics remain in the C++ source analysis. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns reporting the actual tested failure. No new product gate or verifier rule follows.

## Notice it early

The [SC caller-path comparison/CSV](../archive/experiments/sc-static-calls/CALLER-PATH-SPANS-20261011.md)
repeats this at an incoming call. Its alternative callback declaration uses
the checked call as its definition, so the view is unavailable to that call
and the expected refusal fails. Moving the definition to the earlier scalar
extension makes both direct and PHI spans retain the callback field. A
separate native callback storage control already refuses correctly. Raw
failed source/log and corrected controls are in
`results/sc-caller-guards-20261011.tar.gz`; product dominance is unchanged.

Make a negative control fail for the intended reason before evaluating a repair. Inspect the precise LLVM API and declaration placement, and vary metadata availability independently of the storage effect.

## Related lessons

[Numeric code-storage origin](numeric-code-storage-origin.md), [source census authority](source-census-authority.md), [workload oracle boundaries](workload-oracle-boundaries.md).

## Paired scalar selections, October16

The [PX2 scalar-decision prototype](../experiments/proto/archive/performance/sched-shared-scalar-decisions/analysis.md) checked a second select that directly consumes the first select as an arm. An inspection initially expected the dominance query to accept that value at itself. The actual LLVM18 Value/Instruction availability query already refuses it; the added control passes unchanged. A driver assertion expecting a new failure was wrong, not evidence of an unsafe rewrite. Twelve final controls distinguish direct/indirect unavailable inputs from independent same/mixed-width pairs. The raw availability audit is in `results/proto-sched-shared-scalar-decisions-20261016-01/`; no new product gate or verifier rule was added.

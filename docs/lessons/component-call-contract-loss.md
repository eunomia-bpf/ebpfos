# Later passes overwrote a resolved component call

A checked component import can still call the wrong implementation if later callback dispatch, native binding or linkage repair forgets its contract. Matching names or prototypes do not authorize replacing that already-selected target.

## What happened

On 2026-10-05 [ae956720](https://github.com/eunomia-bpf/ebpfos/commit/ae956720) preserved target contracts through metadata-only declaration removal. The previous indirect dispatcher let a legacy export map redirect component `b` to unrelated local `a`, producing six wrong host results. The repaired cut/dispatch fixture passed 24 comparisons with exactly six native transitions. [2b8caf8e](https://github.com/eunomia-bpf/ebpfos/commit/2b8caf8e) then found U's explicit and automatic native-binding passes each converting that resolved import back to a native kfunc: six wrong results and six uncounted native calls per mode. Both modes passed 48 comparisons after honoring the component classification. Raw: `results/lk-indirect-import-20261005.tar.gz` and `results/lk-bound-import-20261005.tar.gz`; the commits retain the complete contemporary reports.

On 2026-10-06 [c4673ef7](https://github.com/eunomia-bpf/ebpfos/commit/c4673ef7) found a linked `.text` provider definition replacing declaration metadata, allowing an unsafe static retry of a pending import. Checking the incoming call contract refused that retry while permitting ordinary member `middle`. Four-vCPU KVM rejected both global-pointer variants, with zero admissions/execution. Raw: `results/lk-import-noalias-boundary-20261006.tar.gz`. Earlier late-linked ordinary oracles passed on a NET-enabled image; unresolved component objects remained uninstalled. These controls proved no dynamic binding, BusyBox gain or speedup.

The revised [October 5 bound-import recovery](../history/data/lk-bound-import-20261005.tar.gz.md) preserves the exact difference between repairing target selection and installing a component. The initial missing-declaration preparation is [a separate fixture failure](optimized-fixture-lost-import-declaration.md). The completed original pair has 96 host comparisons: 24 in each before/after explicit/automatic mode, with six wrong results and six uncounted native calls in each old mode and zero in each corrected mode. A separate current-only repeat supplies 48 more host comparisons without a new baseline. The [measured-scope extract](../history/data/lk-bound-import-20261005.tar.gz.measured-scope.csv) keeps old unresolved imports opening successfully distinct from their canonical guest load rc -22; corrected unresolved imports refuse at libbpf open with -2. Both canonical Linux #24 Clang/LLD 18.1.3 guests load and execute no program. The [actual oracle verdict](../history/data/lk-bound-import-20261005.tar.gz.guest-verdicts.csv) instead belongs to Linux #108 GCC 13.3.0/GNU ld 2.42: one program, four ordinary subprograms, 24 comparisons across CPUs 0–3 and zero composed publication. Those separate [guest identities](../history/data/lk-bound-import-20261005.tar.gz.guest-scope.csv) prevent treating missing native BTF/open refusal as a complete matched verifier comparison or crediting the late-linked oracle as dynamic installation. Per-call cost remains unmeasured; fixing a real wrong target supplies no current WK or BusyBox gain. [Bound-result rows](../history/data/lk-bound-import-20261005.tar.gz.bound-results.csv).

## Root cause

Different passes treated their legacy target maps, declaration section or metadata as authoritative after a checked contract had selected the call. LLVM removal/linking could erase one representation of that decision.

## Options and trade-offs

Repeating name-based binding is easy but can silently change results and bypass checks/accounting. Carrying the resolved target and full ABI/type contract through the actual call and callback target inventory costs compiler work, preserves source selection and permits later passes to refuse conflicts. Unknown providers must remain unresolved, not become implicit native calls. Static linkage can preserve ordinary caller facts but must not dissolve a real separately checked boundary. Today's [compiled-call design](../design.md) removes native import fallbacks entirely; its linker still needs stable resolved identities and actual compatible exports. More metadata is not pointer authority or an admission proof. No performance benefit was measured.

## Decision and rule location

[Design Loading and linking, Verification and Safety](../design.md) own checked typed calls and replaceable boundaries. [AGENTS.md](../../AGENTS.md) forbids hidden native policy. Keep a selected call's contract through optimization and linking, and refuse conflicting later substitutions.

## Notice it early

Use different-result providers with the same signature; include mixed local/component/native callback tables. Run explicit and automatic pass callbacks, declaration removal and late provider linking. Inspect actual calls and counters, and verify that an unresolved provider cannot be installed by a retry.

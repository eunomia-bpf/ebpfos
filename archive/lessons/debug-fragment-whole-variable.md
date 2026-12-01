# A debug fragment covered the entire variable and invalidated the fixture

A metadata negative control must itself be valid LLVM IR before it can
test whether a partial source description is usable. An invalid fragment
can stop the host check before the intended compiler question is reached.

## What happened

On 2026-10-10 [fa215f46](https://github.com/eunomia-bpf/ebpfos/commit/fa215f46)
retained LLVM 18.1.3's rejection of `DW_OP_LLVM_fragment, 0, 64` on a
64-bit pointer variable: `fragment covers entire variable`. Changing the
negative control's fragment to 32 bits made both standalone modules valid.
The partial declaration still supplied no usable complete storage view at
the access. Raw: `results/sc-hub-key-domains-20261010.tar.gz`, including
`candidate-new-test-invalid-fragment-stderr.log`, baseline/candidate schema
sources and JSON with `valid_module: true`.

The broader storage-layout candidate was withheld: 804 core rows and 67
hub/update rows were unchanged, with no stock admission or KVM differential.
The [frozen SC report](https://github.com/eunomia-bpf/ebpfos/blob/fa215f46/archive/experiments/sc-static-calls/STATUS.md)
keeps that scope separate from the host fixture correction.

## Root cause

The fragment expression described the entire variable rather than a proper
part. LLVM rejected the fixture's metadata before its partial-description
control could run. Valid partial metadata then remained insufficient for
complete source-storage description, and neither form grants pointer authority.

## Options and trade-offs

An unfragmented declaration can describe a complete variable when the
source/compiler facts support it. A proper smaller fragment is the faithful
negative control for a partial description. Fabricating a full view from
that fragment would invent information; dropping LLVM validation would hide
the setup defect. Fixing the fixture costs little, changes no executable
source operation and no stock admission rule, and fits [Design P2/P3](../../docs/design.md)'s
source-derived descriptions. This host correction establishes neither runtime
performance nor a newly applicable whole-image compiler repair.

## Decision and rule location

The archived control uses a valid 32-bit fragment and retains its refusal
to supply the complete view. [Design Compilation/Verification](../../docs/design.md)
owns source descriptions; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures
and source scope. The candidate remains withheld, without new product policy.

## Notice it early

Validate the module before running a metadata experiment and inspect the
variable's actual bit size against fragment offset/length. Distinguish an
invalid control from a valid but unusable description and from pointer
capability. Keep setup stderr beside the corrected negative control.

## Related lessons

[Debug-type recovery](debug-type-recovery.md),
[self-use dominance control](dominance-self-use-control.md),
[zero-gain probes](zero-gain-probes.md),
[loaded pointers remain scalars](loaded-pointer-is-scalar.md).


## Empty value records in a boundary census

The October16 [native pointer-field census/diagnostics](../experiments/p-asm-files/native-pointer-fields-20261016/diagnostics.csv) aborts when `dyn_cast<Argument>` receives an empty `dbg.value` location. A one-location debug intrinsic can still have no value. `dyn_cast_or_null` retains a missing witness and its refusal; the valid empty-location control now completes. A separate conditional-load control initially had stale PHI predecessor labels and is corrected before its semantic refusal is counted. Raw failures and final controls are retained by the [analysis](../experiments/p-asm-files/native-pointer-fields-20261016/analysis.md).


The October16 [public-record control/diagnostics](../experiments/p-asm-files/native-public-records-20261016/diagnostics.csv) initially appends new debug metadata after a textual LTO summary. LLVM reports a parser error before the intended unaligned-member refusal. A normal LLVM verify/write round trip removes the summary before constructing the control; the valid final module then reaches and fails the ABI classifier. The failed parse is retained separately and supplies no semantic refusal credit.

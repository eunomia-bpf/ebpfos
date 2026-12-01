# Folding a signed-index bias lost the verifier’s address bounds

Source-equivalent arithmetic can reach the BPF verifier in a shape that loses the useful range relation. A signed-index test that combines extension with biased address calculation can therefore fail for address reasoning rather than the extension rule it was meant to isolate.

## What happened

On 2026-10-10 [2e0fe919](https://github.com/eunomia-bpf/ebpfos/commit/2e0fe919) retains a first generic scalar-entry KVM control whose byte reader independently admitted, followed by rejection of a signed-index table address. LLVM folded the positive bias into the load displacement and stock reasoning lost bounds across the negative shift/add. The attempt executed zero eBPF cases. Revised controls test signed value extension separately; both attempts remain in `results/v-table-fields-20261010.tar.gz`. See [the scalar-entry idiom](../history/idioms/scalar-entry-extension.md).

This workstream inspected the report and did not rerun the control. No full-image gain or generic repair of this address form is claimed.

## Root cause

The optimized address expression combined signed scaling and an implicit displacement in a way that did not retain the verifier’s bounded pointer relation. The report separates this from the successful byte-extension check.

## Options and trade-offs

Combining value and address tests is compact but confounds their failures. Separating signed-value extension from pointer arithmetic costs a small fixture and identifies the actual failed obligation. A future source-faithful address lowering must retain the genuine range relation under stock reasoning; inventing clamps would change Linux semantics. P3/P4 require both sound bounds and the original index behavior. Code shape may affect instruction count, but no performance advantage was measured here.

## Decision and rule location

[The scalar-entry idiom](../history/idioms/scalar-entry-extension.md) owns that normalization; [design P3/P4](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require unchanged stock reasoning and accurate failure attribution. The unresolved address calculation is recorded separately, not hidden by the revised value test.

## Notice it early

Inspect the final BPF address computation and displacement, and vary signed-value and address-range cases independently while retaining the first failed log.

## Related lessons

[scalar entry extension](scalar-entry-extension.md), [loop scalar range](loop-scalar-range.md), [immutable table bounds](immutable-table-bounds.md).

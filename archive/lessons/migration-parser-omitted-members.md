# A migration parser silently omitted the object's pointer member

A field-copy plan can look complete after its layout reader silently drops an unsupported member. Copying every parsed field then preserves only a subset of the real object, with no pointer or ownership argument.

## What happened

On 2026-10-02, c7c1f1d3 repaired an experiment-only pahole/DWARF reader that parsed four scalar members of struct __kfifo but skipped its fifth, void *data, and still generated a migration. It now rejects unrecognized members, accepts only the experiment's u32/unsigned-char shapes, and compares the parsed count with DWARF's member count. The lifecycle record retains pointer-reject.log and the corrected flat-state KVM rerun at results/kfifo-lifecycle-persistent16migrateauto-validated-20261003/. The artifact name is not its commit date. That rerun covers a pointer-free 64-to-68-byte map value; no pointer-containing object migration executed. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c7c1f1d3), [whole lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md), [repaired reader](https://github.com/eunomia-bpf/ebpfos/blob/c7c1f1d3/experiments/kfifo-lifecycle/generate-layout-migration.py).

## Root cause

The regex recognized scalar declarations and treated a pointer declaration as irrelevant output. Inference: a successful parse of some fields was mistaken for a complete layout. This differs from an equal-layout semantic collision: here a real member never entered the plan. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c7c1f1d3), [whole lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md), [repaired reader](https://github.com/eunomia-bpf/ebpfos/blob/c7c1f1d3/experiments/kfifo-lifecycle/generate-layout-migration.py).

## Options and trade-offs

Rejecting unsupported members costs little and preserves an honest boundary, while reducing the experiment's scope. Copying arbitrary pointer bytes would retain neither referent lifetime nor rebinding after migration. Generic C++ BTF traversal can enumerate every real member, but pointer-preserving migration still needs ownership, alias and concurrent-access arguments. Today's in-place data design avoids per-call copying; a changed layout still needs a verified migration. Stock admission of the resulting program does not prove that its plan includes the source's whole state, and no speed benefit was measured. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c7c1f1d3), [whole lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md), [repaired reader](https://github.com/eunomia-bpf/ebpfos/blob/c7c1f1d3/experiments/kfifo-lifecycle/generate-layout-migration.py).

## Decision and rule location

The historical reader refused incomplete layouts. [Design type versions and Safety](../../docs/design.md) requires migration of every live object with preserved abstract state; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes regex product generators. The Python control is evidence, not a product migration implementation. See also [state layout versus meaning](state-layout-versus-meaning.md). [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c7c1f1d3), [whole lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md), [repaired reader](https://github.com/eunomia-bpf/ebpfos/blob/c7c1f1d3/experiments/kfifo-lifecycle/generate-layout-migration.py).

## Notice it early

Use a layout containing a pointer alongside otherwise accepted scalars; compare every source member with the plan. An unsupported member must remain visible, rather than silently shrinking the object. Separate structural coverage from pointer ownership and behavioral preservation. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c7c1f1d3), [whole lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md), [repaired reader](https://github.com/eunomia-bpf/ebpfos/blob/c7c1f1d3/experiments/kfifo-lifecycle/generate-layout-migration.py).

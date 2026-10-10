# Rebasing a frozen initializer could overwrite live state

A rebuilt code or data layout invalidates embedded initializer addresses. Rebinding those addresses must distinguish initializer-owned bytes from state the running kernel has already changed.

## What happened

On 2026-08-27 [8d386813](https://github.com/eunomia-bpf/ebpfos/commit/8d38681372012db4ca84ac23eb8c9cfffdfa5f87) first relaxed the request generator's requirement that a captured runtime belong to the same load image. Its [migration branch](https://github.com/eunomia-bpf/ebpfos/blob/8d38681372012db4ca84ac23eb8c9cfffdfa5f87/tools/component-gen/target_upstream_jit_request.py) indexes old runtime symbols by name, accepts one equal-byte-size match for each new non-code symbol, and copies the old bytes to the new layout's offset. Unmatched or ambiguous symbols are skipped. Copying reads from a separate immutable source snapshot, so this audit does not infer an in-place copy-overlap failure. However, the name/size predicate supplies no type/layout compatibility check or initializer-versus-live-state distinction, and copying pointer-containing bytes alone does not rebase their pointees. Those are inferred limits of this branch, not a recovered August migration failure. Its metadata records the source/target image identities and migrated count; neither is evidence of semantic migration. The scoped tools/tests patch supplies no dedicated state-migration control or KVM witness. The September 8 stale addresses below provide the later concrete evidence.

The 2026-09-08 repairs [commit 5344562f](https://github.com/eunomia-bpf/ebpfos/commit/5344562f), [commit 0c7d57bb](https://github.com/eunomia-bpf/ebpfos/commit/0c7d57bb), [commit 8f33e2a1](https://github.com/eunomia-bpf/ebpfos/commit/8f33e2a1) and [commit f32beaa4](https://github.com/eunomia-bpf/ebpfos/commit/f32beaa4) cover frozen initializers, scheduler pointers, CPU copies and compiler-function pointers. [commit 4a8c9e82](https://github.com/eunomia-bpf/ebpfos/commit/4a8c9e82) records another repair after code layout changed. Their subjects establish repeated rebasing work; they do not establish a completed boot or a measured performance gain.

The [September 8 rebasing review](https://github.com/eunomia-bpf/ebpfos/blob/5344562f/results/frozen-initializer-rebase-20260908-v73/review.md) records exact stale data addresses: current_task still held init_task offset 7140992 after it moved to 7143616, and init_task+1360 still held init_cred 6648144 instead of 6648080. The v32-to-v71 packaging run copied 6,533 symbols, rebound 857 unchanged initializer fields and preserved two runtime-initialized memblock fields. Independent review found explicit-addend, target-bound and nonpointer-copy-overlap defects and repaired all three before that recorded artifact run. The [generated-function follow-up](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82/results/generated-function-field-rebind-20260908-v84/README.md) corrected only the recorded eight-byte constructor field at offset 9490880, from 0xffffffff903b1e10 to 0xffffffff9036f448; its BPF bytes were unchanged from v83 and no unchanged KVM rejection was rerun. These establish layout repair and preserved selected state, not general live migration or BusyBox execution. Raw results/frozen-initializer-rebase-20260908-v73/ and results/generated-function-field-rebind-20260908-v84/. Today’s field ownership must supply this distinction in compiled initialization, without reinstating the retired certificate/private-runtime path.

## Root cause

Inference from this sequence: captured images mixed persistent runtime state with compiler-generated initial addresses, so an indiscriminate refresh would repair one while destroying the other.

Inference from the August branch: a stable symbol name and storage extent were treated as sufficient transfer compatibility. An equal-sized object can have changed fields or initialization, and embedded addresses can outlive a layout change. A copied symbol count reports work performed rather than preserved Linux object meaning. [Migration source](https://github.com/eunomia-bpf/ebpfos/blob/8d38681372012db4ca84ac23eb8c9cfffdfa5f87/tools/component-gen/target_upstream_jit_request.py).

## Options and trade-offs

Keeping stale addresses is inexpensive but can call or access the wrong object. Replacing the whole captured state is simple but can erase Linux updates. Rebinding only actual initializer fields preserves state at greater relocation/ownership effort. A compiled bootstrap must initialize its own dependencies once; today’s design does not permit a persistent native donor or private snapshot executor.

Rejecting a mismatched image avoids this incomplete transfer but blocks reuse of the old capture. Copying same-name/same-size bytes is inexpensive and preserves selected historical updates, while risking incompatible fields and stale references. Migrating by actual field ownership/layout and rebinding only initializer-owned pointers costs compiler/runtime work but can preserve source state; incompatible changes need an explicit transition or an honest refusal. None of these alternatives relaxes stock pointer checks or demonstrates a performance gain. [August migration](https://github.com/eunomia-bpf/ebpfos/commit/8d38681372012db4ca84ac23eb8c9cfffdfa5f87), [current Design field ownership and Bootstrap](../design.md).

## Decision and rule location

[Design Bootstrap and component field ownership](../design.md) owns initialization and state; [AGENTS.md](../../AGENTS.md) retires the old private engine. Faithful bootstrap closure remains open.

## Notice it early

After relinking, inspect embedded code/data addresses and compare untouched runtime fields. Include per-CPU copies and initialization that has already run.

Include an equal-sized changed-layout object, embedded pointers to moved objects, unmatched symbols and already-updated fields when reviewing a transfer. Inspect each skipped/copied field rather than crediting a nonzero migration count as complete initialization. [Original migration predicate](https://github.com/eunomia-bpf/ebpfos/blob/8d38681372012db4ca84ac23eb8c9cfffdfa5f87/tools/component-gen/target_upstream_jit_request.py).

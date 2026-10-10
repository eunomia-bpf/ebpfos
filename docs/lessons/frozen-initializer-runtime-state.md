# Rebasing a frozen initializer could overwrite live state

A rebuilt code or data layout invalidates embedded initializer addresses. Rebinding those addresses must distinguish initializer-owned bytes from state the running kernel has already changed.

## What happened

The 2026-09-08 repairs [commit 5344562f](https://github.com/eunomia-bpf/ebpfos/commit/5344562f), [commit 0c7d57bb](https://github.com/eunomia-bpf/ebpfos/commit/0c7d57bb), [commit 8f33e2a1](https://github.com/eunomia-bpf/ebpfos/commit/8f33e2a1) and [commit f32beaa4](https://github.com/eunomia-bpf/ebpfos/commit/f32beaa4) cover frozen initializers, scheduler pointers, CPU copies and compiler-function pointers. [commit 4a8c9e82](https://github.com/eunomia-bpf/ebpfos/commit/4a8c9e82) records another repair after code layout changed. Their subjects establish repeated rebasing work; they do not establish a completed boot or a measured performance gain.

The [September 8 rebasing review](https://github.com/eunomia-bpf/ebpfos/blob/5344562f/results/frozen-initializer-rebase-20260908-v73/review.md) records exact stale data addresses: current_task still held init_task offset 7140992 after it moved to 7143616, and init_task+1360 still held init_cred 6648144 instead of 6648080. The v32-to-v71 packaging run copied 6,533 symbols, rebound 857 unchanged initializer fields and preserved two runtime-initialized memblock fields. Independent review found explicit-addend, target-bound and nonpointer-copy-overlap defects and repaired all three before that recorded artifact run. The [generated-function follow-up](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82/results/generated-function-field-rebind-20260908-v84/README.md) corrected only the recorded eight-byte constructor field at offset 9490880, from 0xffffffff903b1e10 to 0xffffffff9036f448; its BPF bytes were unchanged from v83 and no unchanged KVM rejection was rerun. These establish layout repair and preserved selected state, not general live migration or BusyBox execution. Raw results/frozen-initializer-rebase-20260908-v73/ and results/generated-function-field-rebind-20260908-v84/. Today’s field ownership must supply this distinction in compiled initialization, without reinstating the retired certificate/private-runtime path.

## Root cause

Inference from this sequence: captured images mixed persistent runtime state with compiler-generated initial addresses, so an indiscriminate refresh would repair one while destroying the other.

## Options and trade-offs

Keeping stale addresses is inexpensive but can call or access the wrong object. Replacing the whole captured state is simple but can erase Linux updates. Rebinding only actual initializer fields preserves state at greater relocation/ownership effort. A compiled bootstrap must initialize its own dependencies once; today’s design does not permit a persistent native donor or private snapshot executor.

## Decision and rule location

[Design Bootstrap and component field ownership](../design.md) owns initialization and state; [AGENTS.md](../../AGENTS.md) retires the old private engine. Faithful bootstrap closure remains open.

## Notice it early

After relinking, inspect embedded code/data addresses and compare untouched runtime fields. Include per-CPU copies and initialization that has already run.

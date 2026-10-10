# Rebasing a frozen initializer could overwrite live state

A rebuilt code or data layout invalidates embedded initializer addresses. Rebinding those addresses must distinguish initializer-owned bytes from state the running kernel has already changed.

## What happened

The 2026-09-08 repairs [commit 5344562f](https://github.com/eunomia-bpf/ebpfos/commit/5344562f), [commit 0c7d57bb](https://github.com/eunomia-bpf/ebpfos/commit/0c7d57bb), [commit 8f33e2a1](https://github.com/eunomia-bpf/ebpfos/commit/8f33e2a1) and [commit f32beaa4](https://github.com/eunomia-bpf/ebpfos/commit/f32beaa4) cover frozen initializers, scheduler pointers, CPU copies and compiler-function pointers. [commit 4a8c9e82](https://github.com/eunomia-bpf/ebpfos/commit/4a8c9e82) records another repair after code layout changed. Their subjects establish repeated rebasing work; they do not establish a completed boot or a measured performance gain.

## Root cause

Inference from this sequence: captured images mixed persistent runtime state with compiler-generated initial addresses, so an indiscriminate refresh would repair one while destroying the other.

## Options and trade-offs

Keeping stale addresses is inexpensive but can call or access the wrong object. Replacing the whole captured state is simple but can erase Linux updates. Rebinding only actual initializer fields preserves state at greater relocation/ownership effort. A compiled bootstrap must initialize its own dependencies once; today’s design does not permit a persistent native donor or private snapshot executor.

## Decision and rule location

[Design Bootstrap and component field ownership](../design.md) owns initialization and state; [AGENTS.md](../../AGENTS.md) retires the old private engine. Faithful bootstrap closure remains open.

## Notice it early

After relinking, inspect embedded code/data addresses and compare untouched runtime fields. Include per-CPU copies and initialization that has already run.

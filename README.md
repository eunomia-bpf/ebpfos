# eBPFOS

eBPFOS explores a deliberately radical systems question: can a running Linux
machine replace the operating system beneath unmodified applications, one live
object at a time, until Linux is only the bootstrap implementation?

The project is organized around one principle:

> Object identity and abstract state persist; implementations may die.

Every file, socket, task, address space, and device queue should be represented
by a stable capability whose implementation can change after a checked state
migration. eBPF supplies safe, loadable implementations.

The terminal condition is deliberately stronger than "Linux leaves the hot
path": all original Linux C code and data become unreachable and reclaimable.
A retired Linux provider must have no control-flow entry, authoritative state,
allocation ownership, or hardware/capability authority. The native C runtime
in this prototype is migration scaffolding, not the permanent trusted core.
The eventual bootstrap, exception, MMU, verifier, and epoch-switch substrate
must itself be emitted as machine-generated or machine-verified low-level code;
all OS policy and object semantics above that substrate are eBPF components.
The normal implementation path remains ordinary C or Rust compiled by LLVM's
BPF backend. ReverseSim/NativeBPF-style machinery is reserved for bounded
assembly leaves that the eBPF ISA cannot express; it must prove and bind the
leaf's semantics without bypassing the component contract or its authority.
The exact terminal certificate and staged handoff are specified in
[`docs/zero-c-architecture.md`](docs/zero-c-architecture.md).

This repository is an early research prototype. It currently contains a Linux
7.1.8 migration runtime with transactional eBPF dispatch and real syscall, VFS,
memory, block, network, driver, scheduler, security, and TCP integration points.
Those points are bootstrap scaffolding, not evidence that the corresponding
Linux subsystems have already been replaced.

## Build and boot in KVM

```sh
git clone --recurse-submodules https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
make kvm-test
```

`make kvm-test` is the canonical first milestone. It builds the pinned
[`eunomia-bpf/ebpfos-linux`](https://github.com/eunomia-bpf/ebpfos-linux)
kernel, eBPF components, and initramfs, then boots the result with `/dev/kvm`.
Host-only compilation and TCG emulation do not count as the KVM result.

Research state and the theory-to-system contract live under `docs/`. Raw runs
are written under `results/`.

The bounded protocol model can be checked independently with:

```sh
make formal-setup formal-check formal-mutants
```

The current custom CELL object is only a dependency test for the nucleus. The
first claim-bearing slice is an already-open tmpfs inode whose covered
read/append implementation and provider-owned state migrate to eBPF while a
stock BusyBox process keeps the same live file description.
